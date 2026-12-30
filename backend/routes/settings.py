"""User settings routes (language, thresholds, TTS, consent-gated voice cloning, feedback)."""

from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from extensions import db
from models import CaregiverProfile
from services import fail, get_current_user, get_or_create_settings, ok

settings_bp = Blueprint("settings", __name__, url_prefix="/api/settings")


@settings_bp.route("", methods=["GET"])
@jwt_required()
def get_settings():
    user = get_current_user()
    if user is None:
        return fail("User not found.", status_code=404)
    settings = get_or_create_settings(user.id)
    data = settings.to_dict()
    if user.role == "caregiver" and user.caregiver_profile:
        cg = user.caregiver_profile
        data["caregiver_notifications"] = {
            "notify_on_emergency": cg.notify_on_emergency,
            "notify_on_pain": cg.notify_on_pain,
            "notify_on_help": cg.notify_on_help,
            "notify_on_all_intents": cg.notify_on_all_intents,
        }
    return ok(data)


@settings_bp.route("", methods=["PUT"])
@jwt_required()
def update_settings():
    user = get_current_user()
    if user is None:
        return fail("User not found.", status_code=404)
    settings = get_or_create_settings(user.id)
    data = request.get_json(silent=True) or {}

    if "language" in data:
        lang = str(data["language"]).strip().lower()[:2]
        if lang not in ("en", "ta", "hi"):
            return fail("language must be one of: en, ta, hi.", status_code=400)
        settings.language = lang
        if user.role == "patient" and user.patient_profile:
            user.patient_profile.preferred_language = lang

    if "confidence_threshold" in data:
        val = float(data["confidence_threshold"])
        if not (0.30 <= val <= 0.99):
            return fail("confidence_threshold must be between 0.30 and 0.99.", status_code=400)
        settings.confidence_threshold = val

    if "emergency_threshold" in data:
        val = float(data["emergency_threshold"])
        if not (0.50 <= val <= 0.99):
            return fail("emergency_threshold must be between 0.50 and 0.99.", status_code=400)
        settings.emergency_threshold = val

    if "require_confirmation" in data:
        settings.require_confirmation = bool(data["require_confirmation"])

    if "tts_voice" in data:
        settings.tts_voice = str(data["tts_voice"]).strip()[:100] or "default"
    if "tts_rate" in data:
        settings.tts_rate = max(0.1, min(2.0, float(data["tts_rate"])))
    if "tts_pitch" in data:
        settings.tts_pitch = max(0.5, min(2.0, float(data["tts_pitch"])))
    if "tts_volume" in data:
        settings.tts_volume = max(0.0, min(1.0, float(data["tts_volume"])))

    if "voice_cloning_consent" in data:
        granted = bool(data["voice_cloning_consent"])
        settings.voice_cloning_consent = granted
        settings.voice_cloning_consent_at = datetime.now(timezone.utc) if granted else None
        if not granted:
            settings.voice_cloning_enabled = False

    if "voice_cloning_enabled" in data:
        want_enable = bool(data["voice_cloning_enabled"])
        if want_enable and not settings.voice_cloning_consent:
            return fail(
                "Cannot enable voice cloning without explicit informed consent.",
                status_code=403,
            )
        settings.voice_cloning_enabled = want_enable

    for flag in ("neuroplasticity_visual", "neuroplasticity_audio", "neuroplasticity_vibration"):
        if flag in data:
            setattr(settings, flag, bool(data[flag]))

    if "notch_frequency" in data:
        nf = float(data["notch_frequency"])
        if nf not in (50.0, 60.0):
            return fail("notch_frequency must be 50 or 60 Hz.", status_code=400)
        settings.notch_frequency = nf

    if user.role == "caregiver" and "caregiver_notifications" in data:
        cg = CaregiverProfile.query.filter_by(user_id=user.id).first()
        prefs = data["caregiver_notifications"] or {}
        if cg and isinstance(prefs, dict):
            for key in (
                "notify_on_emergency",
                "notify_on_pain",
                "notify_on_help",
                "notify_on_all_intents",
            ):
                if key in prefs:
                    setattr(cg, key, bool(prefs[key]))

    db.session.commit()
    out = settings.to_dict()
    if user.role == "caregiver" and user.caregiver_profile:
        cg = user.caregiver_profile
        out["caregiver_notifications"] = {
            "notify_on_emergency": cg.notify_on_emergency,
            "notify_on_pain": cg.notify_on_pain,
            "notify_on_help": cg.notify_on_help,
            "notify_on_all_intents": cg.notify_on_all_intents,
        }
    return ok(out, message="Settings updated successfully.")
