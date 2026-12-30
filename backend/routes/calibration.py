"""Patient-specific brain calibration routes."""

from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, current_app, request

from eeg.acquisition import DeviceUnavailableError
from eeg.device_manager import device_manager
from eeg.feature_extraction import CANONICAL_FEATURE_NAMES, extract_neuralprint_features
from eeg.preprocessing import preprocess_eeg_window
from eeg.signal_quality import assess_signal_quality
from extensions import db
from ml.feature_engineering import CANONICAL_INTENTS, normalize_intent_label
from ml.model_manager import model_manager
from ml.train_model import train_personalized_model
from models import CalibrationSample, CalibrationSession, ModelMetadata
from services import fail, get_current_patient, ok, role_required

calibration_bp = Blueprint("calibration", __name__, url_prefix="/api/calibration")


@calibration_bp.route("/start", methods=["POST"])
@role_required("patient")
def start_calibration():
    patient = get_current_patient()
    if patient is None:
        return fail("Patient profile not found.", status_code=404)

    data = request.get_json(silent=True) or {}
    requested_intents = data.get("target_intents") or list(CANONICAL_INTENTS)
    intents = []
    for raw in requested_intents:
        norm = normalize_intent_label(raw)
        if norm in CANONICAL_INTENTS and norm not in intents:
            intents.append(norm)
    if len(intents) < 2:
        return fail("Calibration requires at least 2 valid target intents.", status_code=400)

    samples_per_intent = max(2, min(50, int(data.get("samples_per_intent_target", 5))))
    is_simulated = bool(data.get("is_simulated", True))
    adapter = device_manager.get_adapter(patient.id)
    if adapter is not None:
        is_simulated = adapter.is_simulated

    # Mark any previous incomplete session as superseded
    CalibrationSession.query.filter_by(
        patient_id=patient.id, status="in_progress"
    ).update({"status": "cancelled"})

    session = CalibrationSession(
        patient_id=patient.id,
        status="in_progress",
        target_intents=intents,
        samples_per_intent_target=samples_per_intent,
        is_simulated=is_simulated,
    )
    db.session.add(session)
    db.session.commit()
    return ok(session.to_dict(), message="Calibration session started.", status_code=201)


@calibration_bp.route("/sample", methods=["POST"])
@role_required("patient")
def record_sample():
    patient = get_current_patient()
    if patient is None:
        return fail("Patient profile not found.", status_code=404)

    data = request.get_json(silent=True) or {}
    session_id = data.get("calibration_session_id")
    if session_id:
        session = CalibrationSession.query.filter_by(
            id=int(session_id), patient_id=patient.id
        ).first()
    else:
        session = (
            CalibrationSession.query.filter_by(patient_id=patient.id, status="in_progress")
            .order_by(CalibrationSession.started_at.desc())
            .first()
        )
    if session is None or session.status != "in_progress":
        return fail("No active calibration session found. Start calibration first.", status_code=404)

    intent = normalize_intent_label(data.get("intent", ""))
    if intent not in CANONICAL_INTENTS:
        return fail(
            f"Invalid intent '{intent}'. Valid intents: {', '.join(CANONICAL_INTENTS)}.",
            status_code=400,
        )

    trial_group = str(data.get("trial_group") or f"session_{session.id}_{intent}_{len(session.samples) // 2}")
    features = data.get("features")
    signal_quality = data.get("signal_quality")
    is_simulated = bool(data.get("is_simulated", session.is_simulated))

    if data.get("channels") is not None:
        fs = float(data.get("sampling_rate", current_app.config["EEG_DEFAULT_SAMPLING_RATE"]))
        try:
            q = assess_signal_quality(data["channels"], fs=fs)
            processed, _ = preprocess_eeg_window(data["channels"], fs=fs)
            features, _ = extract_neuralprint_features(processed, fs=fs)
            signal_quality = q["quality_score"]
        except ValueError as exc:
            return fail(str(exc), status_code=400)
    elif features is None:
        # Attempt capture from the connected EEG device (or simulated adapter)
        try:
            pkt = device_manager.acquire_window(
                patient_id=patient.id,
                duration_sec=float(data.get("duration_sec", 1.0)),
                intent_hint=intent,
            )
            q = assess_signal_quality(pkt["channels"], fs=pkt["sampling_rate"])
            processed, _ = preprocess_eeg_window(pkt["channels"], fs=pkt["sampling_rate"])
            features, _ = extract_neuralprint_features(processed, fs=pkt["sampling_rate"])
            signal_quality = q["quality_score"]
            is_simulated = bool(pkt["is_simulated"])
        except DeviceUnavailableError as exc:
            return fail(
                "No valid EEG sample provided and no EEG device is connected. "
                "Connect a device or supply raw channels/features.",
                status_code=400,
                details=str(exc),
            )

    if not isinstance(features, dict) or not any(
        k in features and features[k] is not None for k in CANONICAL_FEATURE_NAMES
    ):
        return fail("Calibration sample contains no valid NeuralPrint features.", status_code=400)

    sample = CalibrationSample(
        calibration_session_id=session.id,
        patient_id=patient.id,
        intent=intent,
        trial_group=trial_group,
        features_json=features,
        signal_quality=float(signal_quality) if signal_quality is not None else None,
        is_simulated=is_simulated,
    )
    db.session.add(sample)
    if is_simulated:
        session.is_simulated = True
    db.session.commit()

    return ok(
        {
            "sample_id": sample.id,
            "intent": sample.intent,
            "signal_quality": sample.signal_quality,
            "is_simulated": sample.is_simulated,
            "session": session.to_dict(),
        },
        message=f"Calibration sample recorded for '{intent}'.",
        status_code=201,
    )


@calibration_bp.route("/complete", methods=["POST"])
@role_required("patient")
def complete_calibration():
    patient = get_current_patient()
    if patient is None:
        return fail("Patient profile not found.", status_code=404)

    data = request.get_json(silent=True) or {}
    session_id = data.get("calibration_session_id")
    if session_id:
        session = CalibrationSession.query.filter_by(
            id=int(session_id), patient_id=patient.id
        ).first()
    else:
        session = (
            CalibrationSession.query.filter_by(patient_id=patient.id, status="in_progress")
            .order_by(CalibrationSession.started_at.desc())
            .first()
        )
    if session is None:
        return fail("No active calibration session found.", status_code=404)

    samples = list(session.samples)
    if not samples:
        return fail(
            "Cannot complete calibration: no valid EEG samples have been collected yet.",
            status_code=400,
        )

    training_payload = [
        {
            "intent": s.intent,
            "trial_group": s.trial_group,
            "features": s.features_json,
            "is_simulated": s.is_simulated,
        }
        for s in samples
    ]

    try:
        model_path, metrics_report = train_personalized_model(
            training_payload,
            patient_id=patient.id,
            models_dir=current_app.config["MODELS_DIR"],
        )
    except ValueError as exc:
        return fail(str(exc), status_code=400)

    model_manager.invalidate_patient_model(patient.id)

    # Mark previous personalized models inactive
    ModelMetadata.query.filter_by(patient_id=patient.id, is_active=True).update(
        {"is_active": False}
    )
    meta = ModelMetadata(
        patient_id=patient.id,
        model_name=model_path.name,
        algorithm="RandomForest",
        file_path=str(model_path),
        feature_names=CANONICAL_FEATURE_NAMES,
        classes=metrics_report["classes"],
        is_simulated_data=metrics_report["is_simulated_data"],
        is_clinically_validated=False,
        is_active=True,
        accuracy=metrics_report["accuracy"],
        macro_f1=metrics_report["macro_f1"],
        metrics_json=metrics_report,
    )
    db.session.add(meta)

    session.status = "completed"
    session.model_path = str(model_path)
    session.evaluation_metrics = metrics_report
    session.completed_at = datetime.now(timezone.utc)
    patient.is_calibrated = True
    db.session.commit()

    return ok(
        {
            "session": session.to_dict(),
            "model": meta.to_dict(),
            "evaluation": metrics_report,
        },
        message="Personalized model trained and calibration completed.",
    )


@calibration_bp.route("/status", methods=["GET"])
@role_required("patient")
def get_status():
    patient = get_current_patient()
    if patient is None:
        return fail("Patient profile not found.", status_code=404)

    active = (
        CalibrationSession.query.filter_by(patient_id=patient.id)
        .order_by(CalibrationSession.started_at.desc())
        .first()
    )
    active_model = model_manager.status(patient.id)
    demo_report = model_manager.get_demo_evaluation_report()
    return ok(
        {
            "is_calibrated": patient.is_calibrated,
            "latest_session": active.to_dict() if active else None,
            "active_model": active_model,
            "demo_evaluation": demo_report,
        }
    )
