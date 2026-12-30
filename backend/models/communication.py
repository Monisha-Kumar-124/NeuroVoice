"""Communication history and caregiver emergency notification models."""

from __future__ import annotations

from datetime import datetime, timezone

from extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CommunicationHistory(db.Model):
    __tablename__ = "communication_history"
    __table_args__ = (
        db.Index("ix_comm_patient_created", "patient_id", "created_at"),
    )

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(
        db.Integer, db.ForeignKey("patient_profiles.id"), nullable=False, index=True
    )
    intent = db.Column(db.String(40), nullable=False, index=True)
    top_candidate_intent = db.Column(db.String(40), nullable=True)
    sentence = db.Column(db.Text, nullable=False)
    language = db.Column(db.String(10), default="en", nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    signal_quality = db.Column(db.Float, nullable=True)
    source = db.Column(db.String(30), default="eeg_prediction", nullable=False)
    # source: eeg_prediction | manual_assist | simulated_prediction
    is_simulated = db.Column(db.Boolean, default=True, nullable=False)
    model_used = db.Column(db.String(120), nullable=True)
    status = db.Column(db.String(30), default="pending_confirmation", nullable=False)
    # status: pending_confirmation | confirmed | spoken | uncertain | cancelled
    priority = db.Column(db.String(20), default="normal", nullable=False)
    neuroplasticity_feedback = db.Column(db.JSON, nullable=True)
    caregiver_notified = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    confirmed_at = db.Column(db.DateTime(timezone=True), nullable=True)

    patient = db.relationship("PatientProfile", backref="communications")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "patient_name": self.patient.user.full_name if self.patient and self.patient.user else None,
            "intent": self.intent,
            "top_candidate_intent": self.top_candidate_intent,
            "sentence": self.sentence,
            "language": self.language,
            "confidence": round(float(self.confidence), 4),
            "signal_quality": (
                round(float(self.signal_quality), 4) if self.signal_quality is not None else None
            ),
            "source": self.source,
            "is_simulated": self.is_simulated,
            "model_used": self.model_used,
            "status": self.status,
            "priority": self.priority,
            "neuroplasticity_feedback": self.neuroplasticity_feedback,
            "caregiver_notified": self.caregiver_notified,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "confirmed_at": self.confirmed_at.isoformat() if self.confirmed_at else None,
        }


class EmergencyNotification(db.Model):
    __tablename__ = "emergency_notifications"
    __table_args__ = (
        db.Index("ix_notif_caregiver_status", "caregiver_id", "status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    communication_id = db.Column(
        db.Integer, db.ForeignKey("communication_history.id"), nullable=False, index=True
    )
    patient_id = db.Column(
        db.Integer, db.ForeignKey("patient_profiles.id"), nullable=False, index=True
    )
    caregiver_id = db.Column(
        db.Integer, db.ForeignKey("caregiver_profiles.id"), nullable=False, index=True
    )
    intent = db.Column(db.String(40), nullable=False)
    severity = db.Column(db.String(20), default="high", nullable=False)  # critical | high | normal
    message = db.Column(db.Text, nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    is_simulated = db.Column(db.Boolean, default=True, nullable=False)
    status = db.Column(db.String(20), default="unread", nullable=False)  # unread | acknowledged
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    acknowledged_at = db.Column(db.DateTime(timezone=True), nullable=True)

    patient = db.relationship("PatientProfile", backref="notifications")
    caregiver = db.relationship("CaregiverProfile", backref="notifications")
    communication = db.relationship("CommunicationHistory", backref="notifications")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "communication_id": self.communication_id,
            "patient_id": self.patient_id,
            "patient_name": self.patient.user.full_name if self.patient and self.patient.user else None,
            "caregiver_id": self.caregiver_id,
            "intent": self.intent,
            "severity": self.severity,
            "message": self.message,
            "confidence": round(float(self.confidence), 4),
            "is_simulated": self.is_simulated,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None,
        }
