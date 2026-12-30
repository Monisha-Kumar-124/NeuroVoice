"""Caregiver notification dispatch service.

Safety invariant: ONLY confirmed communications dispatch emergency alerts to
caregivers. Uncertain or pending predictions never trigger confirmed emergency alerts.
"""

from __future__ import annotations

from extensions import db
from models import CaregiverPatientLink, CaregiverProfile, CommunicationHistory, EmergencyNotification


def _should_notify(caregiver: CaregiverProfile, intent: str) -> bool:
    if caregiver.notify_on_all_intents:
        return True
    if intent == "emergency" and caregiver.notify_on_emergency:
        return True
    if intent == "pain" and caregiver.notify_on_pain:
        return True
    if intent == "help" and caregiver.notify_on_help:
        return True
    return False


def _severity_for_intent(intent: str) -> str:
    if intent == "emergency":
        return "critical"
    if intent in ("pain", "help"):
        return "high"
    return "normal"


def dispatch_caregiver_notifications(comm: CommunicationHistory) -> list[EmergencyNotification]:
    """Create notifications for all linked caregivers for a confirmed communication event."""
    if comm.status not in ("confirmed", "spoken"):
        # Hard safety gate: never alert on unconfirmed or uncertain intents
        return []
    if comm.intent == "uncertain":
        return []

    links = CaregiverPatientLink.query.filter_by(
        patient_id=comm.patient_id, status="active"
    ).all()
    if not links:
        return []

    created: list[EmergencyNotification] = []
    severity = _severity_for_intent(comm.intent)
    prefix = "[SIMULATED] " if comm.is_simulated else ""

    for link in links:
        caregiver = db.session.get(CaregiverProfile, link.caregiver_id)
        if caregiver is None or not _should_notify(caregiver, comm.intent):
            continue
        # Avoid duplicate notifications for the same communication + caregiver
        existing = EmergencyNotification.query.filter_by(
            communication_id=comm.id, caregiver_id=caregiver.id
        ).first()
        if existing is not None:
            continue

        notif = EmergencyNotification(
            communication_id=comm.id,
            patient_id=comm.patient_id,
            caregiver_id=caregiver.id,
            intent=comm.intent,
            severity=severity,
            message=f"{prefix}{comm.sentence}",
            confidence=comm.confidence,
            is_simulated=comm.is_simulated,
            status="unread",
        )
        db.session.add(notif)
        created.append(notif)

    if created:
        comm.caregiver_notified = True
        db.session.commit()
    return created
