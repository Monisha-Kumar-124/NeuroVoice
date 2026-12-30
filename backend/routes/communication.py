"""Communication generation, confirmation, multilingual lookup, voice synthesis, and history routes."""

from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, request

from communication import (
    ConsentRequiredError,
    VoiceSynthesisEngine,
    get_all_translations,
    get_intent_priority,
    intent_to_sentence,
    normalize_intent,
    normalize_language,
)
from extensions import db
from ml.feature_engineering import CANONICAL_INTENTS
from models import CommunicationHistory
from notifications import dispatch_caregiver_notifications
from services import (
    fail,
    get_current_patient,
    get_current_user,
    get_or_create_settings,
    ok,
    role_required,
)

communication_bp = Blueprint("communication", __name__, url_prefix="/api/communication")
voice_bp = Blueprint("voice", __name__, url_prefix="/api/voice")
neuro_bp = Blueprint("neuroplasticity", __name__, url_prefix="/api/neuroplasticity")

_voice_engine = VoiceSynthesisEngine()


@communication_bp.route("/translations", methods=["GET"])
def translations():
    return ok(get_all_translations())


@communication_bp.route("/generate", methods=["POST"])
@role_required("patient")
def generate_communication():
    user = get_current_user()
    patient = get_current_patient()
    if user is None or patient is None:
        return fail("Patient profile not found.", status_code=404)

    settings = get_or_create_settings(user.id)
    data = request.get_json(silent=True) or {}
    intent = normalize_intent(data.get("intent", ""))
    if intent not in CANONICAL_INTENTS:
        return fail(
            f"Invalid intent '{intent}'. Supported: {', '.join(CANONICAL_INTENTS)}.",
            status_code=400,
        )

    language = normalize_language(data.get("lang") or data.get("language") or settings.language)
    sentence = intent_to_sentence(intent, language=language)
    priority = get_intent_priority(intent)
    confidence = float(data.get("confidence", 1.0))
    confirmed = bool(data.get("confirmed", False))
    is_simulated = bool(data.get("is_simulated", False))
    notify_caregiver = bool(data.get("notify_caregiver", intent in ("emergency", "pain", "help")))

    # Emergency requires explicit confirmation unless user already passed confirmed=True
    if intent == "emergency" and not confirmed:
        status = "pending_confirmation"
    else:
        status = "confirmed" if confirmed or not settings.require_confirmation else "pending_confirmation"

    comm = CommunicationHistory(
        patient_id=patient.id,
        intent=intent,
        top_candidate_intent=intent,
        sentence=sentence,
        language=language,
        confidence=max(0.0, min(1.0, confidence)),
        source="manual_assist",
        is_simulated=is_simulated,
        model_used=None,
        status=status,
        priority=priority["label"],
        confirmed_at=datetime.now(timezone.utc) if status == "confirmed" else None,
    )
    db.session.add(comm)
    patient.last_intent = intent
    patient.last_communication_at = datetime.now(timezone.utc)
    db.session.commit()

    alerts = []
    if notify_caregiver and comm.status == "confirmed":
        alerts = [n.to_dict() for n in dispatch_caregiver_notifications(comm)]

    return ok(
        {
            "communication": comm.to_dict(),
            "sentence": sentence,
            "language": language,
            "priority": priority,
            "caregiver_alerts_sent": len(alerts),
        },
        message="Communication generated.",
        status_code=201,
    )


@communication_bp.route("/<int:comm_id>/confirm", methods=["POST"])
@role_required("patient")
def confirm_communication(comm_id: int):
    patient = get_current_patient()
    if patient is None:
        return fail("Patient profile not found.", status_code=404)

    comm = CommunicationHistory.query.filter_by(id=comm_id, patient_id=patient.id).first()
    if comm is None:
        return fail("Communication record not found.", status_code=404)

    data = request.get_json(silent=True) or {}
    action = str(data.get("action", "confirm")).strip().lower()
    if action == "cancel":
        comm.status = "cancelled"
        db.session.commit()
        return ok({"communication": comm.to_dict()}, message="Communication cancelled.")

    override_intent = data.get("intent")
    if override_intent:
        norm = normalize_intent(override_intent)
        if norm not in CANONICAL_INTENTS:
            return fail("Invalid override intent.", status_code=400)
        comm.intent = norm
        comm.sentence = intent_to_sentence(norm, language=comm.language)
        comm.priority = get_intent_priority(norm)["label"]

    if comm.intent == "uncertain":
        return fail(
            "Cannot confirm an 'uncertain' prediction without selecting a valid intent.",
            status_code=400,
        )

    comm.status = "confirmed"
    comm.confirmed_at = datetime.now(timezone.utc)
    patient.last_intent = comm.intent
    patient.last_communication_at = comm.confirmed_at
    db.session.commit()

    alerts = [n.to_dict() for n in dispatch_caregiver_notifications(comm)]
    return ok(
        {
            "communication": comm.to_dict(),
            "caregiver_alerts_sent": len(alerts),
        },
        message="Communication confirmed.",
    )


@communication_bp.route("/history", methods=["GET"])
@role_required("patient")
def communication_history():
    patient = get_current_patient()
    if patient is None:
        return fail("Patient profile not found.", status_code=404)

    query = CommunicationHistory.query.filter_by(patient_id=patient.id)

    intent_filter = request.args.get("intent", "").strip().lower()
    if intent_filter:
        query = query.filter(CommunicationHistory.intent == normalize_intent(intent_filter))

    status_filter = request.args.get("status", "").strip().lower()
    if status_filter:
        query = query.filter(CommunicationHistory.status == status_filter)

    search = request.args.get("search", "").strip()
    if search:
        like_term = f"%{search}%"
        query = query.filter(
            (CommunicationHistory.sentence.ilike(like_term))
            | (CommunicationHistory.intent.ilike(like_term))
        )

    date_from = request.args.get("date_from", "").strip()
    if date_from:
        try:
            dt_from = datetime.fromisoformat(date_from.replace("Z", "+00:00"))
            query = query.filter(CommunicationHistory.created_at >= dt_from)
        except ValueError:
            return fail("Invalid date_from ISO format.", status_code=400)

    date_to = request.args.get("date_to", "").strip()
    if date_to:
        try:
            dt_to = datetime.fromisoformat(date_to.replace("Z", "+00:00"))
            query = query.filter(CommunicationHistory.created_at <= dt_to)
        except ValueError:
            return fail("Invalid date_to ISO format.", status_code=400)

    limit = min(250, max(1, int(request.args.get("limit", 100))))
    records = query.order_by(CommunicationHistory.created_at.desc()).limit(limit).all()
    return ok({"history": [r.to_dict() for r in records], "count": len(records)})


@voice_bp.route("/synthesize", methods=["POST"])
@role_required("patient", "caregiver")
def synthesize_voice():
    user = get_current_user()
    if user is None:
        return fail("User not found.", status_code=404)
    settings = get_or_create_settings(user.id)
    data = request.get_json(silent=True) or {}

    text = str(data.get("text", "")).strip()
    if not text:
        return fail("text is required for voice synthesis.", status_code=400)

    use_cloning = bool(data.get("use_voice_cloning", settings.voice_cloning_enabled))
    consent_granted = bool(settings.voice_cloning_consent)

    try:
        result = _voice_engine.synthesize(
            text=text,
            language=normalize_language(data.get("language") or settings.language),
            rate=float(data.get("rate", settings.tts_rate)),
            pitch=float(data.get("pitch", settings.tts_pitch)),
            volume=float(data.get("volume", settings.tts_volume)),
            voice_name=str(data.get("voice_name", settings.tts_voice)),
            use_voice_cloning=use_cloning,
            consent_granted=consent_granted,
            speak_on_server=bool(data.get("speak_on_server", False)),
        )
    except ConsentRequiredError as exc:
        return fail(str(exc), status_code=403, details={"consent_required": True})
    return ok(result, message="Voice synthesis configuration ready.")


@neuro_bp.route("/progress", methods=["GET"])
@role_required("patient")
def neuroplasticity_progress():
    patient = get_current_patient()
    if patient is None:
        return fail("Patient profile not found.", status_code=404)

    recent = (
        CommunicationHistory.query.filter_by(patient_id=patient.id)
        .filter(CommunicationHistory.neuroplasticity_feedback.isnot(None))
        .order_by(CommunicationHistory.created_at.desc())
        .limit(20)
        .all()
    )
    triggered_count = sum(
        1 for c in recent if (c.neuroplasticity_feedback or {}).get("triggered") is True
    )
    return ok(
        {
            "overall_progress_pct": round(float(patient.neuroplasticity_progress or 0.0), 2),
            "recent_attempts": len(recent),
            "recent_reinforced_count": triggered_count,
            "recent_feedback": [
                {
                    "intent": c.intent,
                    "confidence": c.confidence,
                    "signal_quality": c.signal_quality,
                    "feedback": c.neuroplasticity_feedback,
                    "created_at": c.created_at.isoformat() if c.created_at else None,
                }
                for c in recent
            ],
            "clinical_disclaimer": (
                "Neuroplasticity feedback reflects training session engagement metrics only "
                "and is not a clinically validated measure of neurological recovery."
            ),
        }
    )
