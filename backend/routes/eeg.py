"""EEG device management, live streaming, preprocessing, and feature extraction routes."""

from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, current_app, request

from eeg.acquisition import DeviceUnavailableError
from eeg.device_manager import device_manager
from eeg.feature_extraction import extract_neuralprint_features
from eeg.preprocessing import preprocess_eeg_window
from eeg.signal_quality import assess_signal_quality
from extensions import db
from models import EegSample, EegSession
from services import fail, get_current_patient, get_current_user, get_or_create_settings, ok, role_required

eeg_bp = Blueprint("eeg", __name__, url_prefix="/api/eeg")


@eeg_bp.route("/devices", methods=["GET"])
@role_required("patient", "caregiver")
def list_devices():
    return ok({"devices": device_manager.available_devices()})


@eeg_bp.route("/connect", methods=["POST"])
@role_required("patient")
def connect_device():
    patient = get_current_patient()
    if patient is None:
        return fail("Patient profile not found.", status_code=404)

    data = request.get_json(silent=True) or {}
    device_type = str(data.get("device_type", "simulated")).strip().lower()
    sampling_rate = data.get("sampling_rate")
    port = str(data.get("port", "")).strip() or None

    try:
        info = device_manager.connect(
            patient_id=patient.id,
            device_type=device_type,
            sampling_rate=float(sampling_rate) if sampling_rate is not None else None,
            port=port,
        )
    except ValueError as exc:
        return fail(str(exc), status_code=400)
    except DeviceUnavailableError as exc:
        return fail(str(exc), status_code=503, details={"hardware_available": False})

    # Close any stale active sessions for this patient
    EegSession.query.filter_by(patient_id=patient.id, status="active").update(
        {"status": "disconnected", "ended_at": datetime.now(timezone.utc)}
    )
    session = EegSession(
        patient_id=patient.id,
        device_type=info["device_type"],
        device_name=info["display_name"],
        channels=info["channel_count"],
        sampling_rate=info["sampling_rate"],
        is_simulated=info["is_simulated"],
        status="active",
    )
    db.session.add(session)
    db.session.commit()

    device_manager.set_session_id(patient.id, session.id)
    patient.preferred_device_type = info["device_type"]
    db.session.commit()

    info["session_id"] = session.id
    return ok(info, message=f"Connected to {info['display_name']}.")


@eeg_bp.route("/disconnect", methods=["POST"])
@role_required("patient")
def disconnect_device():
    patient = get_current_patient()
    if patient is None:
        return fail("Patient profile not found.", status_code=404)

    active_session_id = device_manager.get_session_id(patient.id)
    device_manager.disconnect(patient.id)

    if active_session_id:
        session = db.session.get(EegSession, active_session_id)
        if session and session.patient_id == patient.id:
            session.status = "disconnected"
            session.ended_at = datetime.now(timezone.utc)
            db.session.commit()

    return ok(device_manager.get_status(patient.id), message="EEG device disconnected.")


@eeg_bp.route("/status", methods=["GET"])
@role_required("patient")
def get_status():
    patient = get_current_patient()
    if patient is None:
        return fail("Patient profile not found.", status_code=404)
    return ok(device_manager.get_status(patient.id))


@eeg_bp.route("/stream", methods=["POST"])
@role_required("patient")
def stream_eeg():
    user = get_current_user()
    patient = get_current_patient()
    if user is None or patient is None:
        return fail("Patient profile not found.", status_code=404)

    data = request.get_json(silent=True) or {}
    settings = get_or_create_settings(user.id)
    notch_freq = float(data.get("notch_freq", settings.notch_frequency or current_app.config["EEG_NOTCH_FREQ"]))

    raw_channels = data.get("channels")
    if raw_channels is not None:
        # Client supplied an actual EEG window
        fs = float(data.get("sampling_rate", current_app.config["EEG_DEFAULT_SAMPLING_RATE"]))
        is_simulated = bool(data.get("is_simulated", False))
        channel_names = data.get("channel_names") or [f"CH{i+1}" for i in range(len(raw_channels))]
    else:
        # Acquire from the patient's connected adapter
        duration_sec = float(data.get("duration_sec", 1.0))
        intent_hint = data.get("intent_hint")
        try:
            packet = device_manager.acquire_window(
                patient_id=patient.id,
                duration_sec=duration_sec,
                intent_hint=str(intent_hint) if intent_hint else None,
            )
        except DeviceUnavailableError as exc:
            return fail(str(exc), status_code=409)
        raw_channels = packet["channels"]
        fs = float(packet["sampling_rate"])
        is_simulated = bool(packet["is_simulated"])
        channel_names = packet["channel_names"]

    try:
        quality = assess_signal_quality(raw_channels, fs=fs, notch_freq=notch_freq)
        processed, preproc_status = preprocess_eeg_window(
            raw_channels, fs=fs, notch_freq=notch_freq, lowcut=0.5, highcut=50.0, ma_window=3
        )
        features, feature_meta = extract_neuralprint_features(processed, fs=fs)
    except ValueError as exc:
        return fail(str(exc), status_code=400)

    device_manager.update_latest(patient.id, features, feature_meta, quality)

    # Persist lightweight feature summary linked to active session (no raw bulk retention bloat)
    session_id = device_manager.get_session_id(patient.id)
    if session_id:
        db.session.add(
            EegSample(
                session_id=session_id,
                patient_id=patient.id,
                is_simulated=is_simulated,
                signal_quality=quality["quality_score"],
                amplitude_uv=quality["amplitude_uv"],
                features_json=features,
            )
        )
        db.session.commit()

    # Downsample waveform slightly for smooth mobile UI rendering (max 256 points/ch)
    step = max(1, processed.shape[1] // 256)
    waveform_preview = [
        [round(float(v), 3) for v in processed[ch][::step]]
        for ch in range(processed.shape[0])
    ]

    return ok(
        {
            "is_simulated": is_simulated,
            "channel_names": channel_names,
            "sampling_rate": fs,
            "waveform": waveform_preview,
            "signal_quality": quality,
            "preprocessing": preproc_status,
            "features": features,
            "feature_metadata": feature_meta,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
        message="EEG window processed successfully.",
    )


@eeg_bp.route("/features", methods=["GET"])
@role_required("patient")
def get_features():
    patient = get_current_patient()
    if patient is None:
        return fail("Patient profile not found.", status_code=404)

    latest = device_manager.get_latest_features(patient.id)
    if latest is None:
        return fail(
            "No EEG features extracted yet. Connect a device and stream EEG data first.",
            status_code=404,
        )
    return ok(latest)
