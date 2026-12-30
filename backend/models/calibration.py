"""Calibration session and sample SQLAlchemy models."""

from __future__ import annotations

from datetime import datetime, timezone

from extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CalibrationSession(db.Model):
    __tablename__ = "calibration_sessions"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(
        db.Integer, db.ForeignKey("patient_profiles.id"), nullable=False, index=True
    )
    status = db.Column(db.String(30), default="in_progress", nullable=False)
    target_intents = db.Column(db.JSON, nullable=False)
    samples_per_intent_target = db.Column(db.Integer, default=5, nullable=False)
    is_simulated = db.Column(db.Boolean, default=True, nullable=False)
    model_path = db.Column(db.String(500), nullable=True)
    evaluation_metrics = db.Column(db.JSON, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    started_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True)

    samples = db.relationship(
        "CalibrationSample", backref="calibration_session", cascade="all, delete-orphan"
    )

    def to_dict(self, include_counts: bool = True) -> dict:
        data = {
            "id": self.id,
            "patient_id": self.patient_id,
            "status": self.status,
            "target_intents": self.target_intents,
            "samples_per_intent_target": self.samples_per_intent_target,
            "is_simulated": self.is_simulated,
            "model_path": self.model_path,
            "evaluation_metrics": self.evaluation_metrics,
            "notes": self.notes,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }
        if include_counts:
            counts: dict[str, int] = {intent: 0 for intent in (self.target_intents or [])}
            for s in self.samples:
                counts[s.intent] = counts.get(s.intent, 0) + 1
            data["intent_sample_counts"] = counts
            data["total_samples"] = len(self.samples)
        return data


class CalibrationSample(db.Model):
    __tablename__ = "calibration_samples"

    id = db.Column(db.Integer, primary_key=True)
    calibration_session_id = db.Column(
        db.Integer, db.ForeignKey("calibration_sessions.id"), nullable=False, index=True
    )
    patient_id = db.Column(
        db.Integer, db.ForeignKey("patient_profiles.id"), nullable=False, index=True
    )
    intent = db.Column(db.String(40), nullable=False, index=True)
    trial_group = db.Column(db.String(64), nullable=False, index=True)
    features_json = db.Column(db.JSON, nullable=False)
    signal_quality = db.Column(db.Float, nullable=True)
    is_simulated = db.Column(db.Boolean, default=True, nullable=False)
    recorded_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
