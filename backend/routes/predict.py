"""Prediction and prediction history routes."""

from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, request

from communication.intent_engine import get_intent_priority, intent_to_sentence, normalize_language
from communication.neuroplasticity import evaluate_feedback
from eeg.acquisition import DeviceUnavailableError
from eeg.device_manager import device_manager
from eeg.feature_extraction import extract_neuralprint_features
from eeg.preprocessing import preprocess_eeg_window
from eeg.signal_quality import assess_signal_quality
from extensions import db
from ml.model_manager import ModelNotLoadedError
from ml.predict import predict_intent
from models import CommunicationHistory
from services import (
    fail,
    get_current_patient,
    get_current_user,
    get_or_create_settings,
    ok,
    role_required,
)

predict_bp = Blueprint("predict", __name__, url_prefix="/api/predict")


@predict_bp.route("", methods=["POST"])
@role_required("patient")
def run_prediction():
    user = get_current_user()
    patient = get_current_patient()
    if user is None or patient is None:
        return fail("Patient profile not found.", status_code=404)

    settings = get_or_create_settings(user.id)
    data = request.get_json(silent=True) or {}

    language = normalize_language(data.get("lang") or data.get("language") or settings.language)
    conf_threshold = float(data.get("confidence_threshold", settings.confidence_threshold))
    emerg_threshold = float(data.get("emergency_threshold", settings.emergency_threshold))

    features = data.get("features")
    signal_quality: float | None = data.get("signal_quality")
    is_simulated = bool(data.get("is_simulated", True))
    source = "simulated_prediction" if is_simulated else "eeg_prediction"

    if features is None:
        # Check if raw channels were supplied
        if data.get("channels") is not None:
            fs = float(data.get("sampling_rate", 256.0))
            try:
                q = assess_signal_quality(data["channels"], fs=fs, notch_freq=settings.notch_frequency)
                processed, _ = preprocess_eeg_window(data["channels"], fs=fs, notch_freq=settings.notch_frequency)
                features, _ = extract_neuralprint_features(processed, fs=fs)
                signal_quality = q["quality_score"]
                is_simulated = bool(data.get("is_simulated", False))
                source = "simulated_prediction" if is_simulated else "eeg_prediction"
            except ValueError as exc:
                return fail(str(exc), status_code=400)
        # Support legacy field names (Entropy, Gamma_burst, Coherence) or pull from connected device
        elif any(k in data for k in ("Entropy", "Gamma_burst", "Coherence")):
            features = {
                "spectral_entropy": float(data.get("Entropy", 0.0)),
                "gamma_burst_activity": float(data.get("Gamma_burst", 0.0)),
                "inter_channel_coherence": float(data.get("Coherence", 0.0)),
            }
        else:
            # Pull from active device adapter (or cached latest features)
            intent_hint = data.get("intent_hint")
            try:
                pkt = device_manager.acquire_window(
                    patient_id=patient.id,
                    duration_sec=float(data.get("duration_sec", 1.0)),
                    intent_hint=str(intent_hint) if intent_hint else None,
                )
                q = assess_signal_quality(pkt["channels"], fs=pkt["sampling_rate"], notch_freq=settings.notch_frequency)
                processed, _ = preprocess_eeg_window(
                    pkt["channels"], fs=pkt["sampling_rate"], notch_freq=settings.notch_frequency
                )
                features, meta = extract_neuralprint_features(processed, fs=pkt["sampling_rate"])
                device_manager.update_latest(patient.id, features, meta, q)
                signal_quality = q["quality_score"]
                is_simulated = bool(pkt["is_simulated"])
                source = "simulated_prediction" if is_simulated else "eeg_prediction"
            except DeviceUnavailableError:
                latest = device_manager.get_latest_features(patient.id)
                if latest is None:
                    return fail(
                        "No EEG features supplied and no EEG device is connected. "
                        "Connect a device via /api/eeg/connect or supply 'features'/'channels'.",
                        status_code=400,
                    )
                features = latest["features"]
                if latest.get("signal_quality"):
                    signal_quality = latest["signal_quality"].get("quality_score")

    try:
        result = predict_intent(
            features,
            patient_id=patient.id,
            confidence_threshold=conf_threshold,
            emergency_threshold=emerg_threshold,
            require_confirmation_setting=settings.require_confirmation,
        )
    except ModelNotLoadedError as exc:
        return fail(str(exc), status_code=503, details={"model_loaded": False})
    except Exception as exc:
        return fail(f"Prediction failed: {exc}", status_code=500)

    predicted_intent = result["predicted_intent"]
    sentence = intent_to_sentence(predicted_intent, language=language)
    priority = get_intent_priority(predicted_intent if not result["is_uncertain"] else result["top_candidate"])

    # Neuroplasticity feedback is evaluated only for non-uncertain predictions
    feedback = evaluate_feedback(
        intent=result["top_candidate"] if not result["is_uncertain"] else "uncertain",
        confidence=result["confidence"],
        signal_quality=signal_quality,
        current_progress=patient.neuroplasticity_progress,
        visual_enabled=settings.neuroplasticity_visual,
        audio_enabled=settings.neuroplasticity_audio,
        vibration_enabled=settings.neuroplasticity_vibration,
    )
    if feedback.get("triggered") and not result["is_uncertain"]:
        patient.neuroplasticity_progress = feedback["progress_after"]

    # Determine status: NEVER auto-confirm uncertain predictions or emergencies
    if result["is_uncertain"]:
        comm_status = "uncertain"
    elif result["requires_confirmation"]:
        comm_status = "pending_confirmation"
    else:
        comm_status = "confirmed"

    comm = CommunicationHistory(
        patient_id=patient.id,
        intent=predicted_intent,
        top_candidate_intent=result["top_candidate"],
        sentence=sentence,
        language=language,
        confidence=result["confidence"],
        signal_quality=signal_quality,
        source=source,
        is_simulated=is_simulated or result["is_simulated_model_data"],
        model_used=result["model_used"],
        status=comm_status,
        priority=priority["label"],
        neuroplasticity_feedback=feedback,
        confirmed_at=datetime.now(timezone.utc) if comm_status == "confirmed" else None,
    )
    db.session.add(comm)
    patient.last_intent = predicted_intent
    patient.last_communication_at = datetime.now(timezone.utc)
    db.session.commit()

    # Only dispatch caregiver notification automatically if it is genuinely confirmed & non-emergency
    caregiver_alerts = []
    if comm.status == "confirmed" and comm.intent != "emergency":
        from notifications import dispatch_caregiver_notifications

        caregiver_alerts = [n.to_dict() for n in dispatch_caregiver_notifications(comm)]

    return ok(
        {
            **result,
            "sentence": sentence,
            "language": language,
            "priority": priority,
            "signal_quality": signal_quality,
            "is_simulated": comm.is_simulated,
            "communication": comm.to_dict(),
            "neuroplasticity_feedback": feedback,
            "caregiver_alerts_sent": len(caregiver_alerts),
            "features_used": features,
        },
        message=(
            "Prediction uncertain; please confirm or repeat."
            if result["is_uncertain"]
            else f"Predicted intent: {predicted_intent.upper()}."
        ),
    )


@predict_bp.route("/history", methods=["GET"])
@role_required("patient")
def prediction_history():
    patient = get_current_patient()
    if patient is None:
        return fail("Patient profile not found.", status_code=404)

    limit = min(200, max(1, int(request.args.get("limit", 50))))
    items = (
        CommunicationHistory.query.filter_by(patient_id=patient.id)
        .filter(CommunicationHistory.source.in_(["eeg_prediction", "simulated_prediction"]))
        .order_by(CommunicationHistory.created_at.desc())
        .limit(limit)
        .all()
    )
    return ok({"predictions": [i.to_dict() for i in items], "count": len(items)})
