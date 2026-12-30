"""EEG session and sample models with retention pruning."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class EegSession(db.Model):
    __tablename__ = "eeg_sessions"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(
        db.Integer, db.ForeignKey("patient_profiles.id"), nullable=False, index=True
    )
    device_type = db.Column(db.String(40), nullable=False)
    device_name = db.Column(db.String(120), nullable=True)
    channels = db.Column(db.Integer, default=2, nullable=False)
    sampling_rate = db.Column(db.Float, default=256.0, nullable=False)
    is_simulated = db.Column(db.Boolean, default=True, nullable=False)
    status = db.Column(db.String(20), default="active", nullable=False)  # active | disconnected
    started_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    ended_at = db.Column(db.DateTime(timezone=True), nullable=True)

    samples = db.relationship("EegSample", backref="session", cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "device_type": self.device_type,
            "device_name": self.device_name,
            "channels": self.channels,
            "sampling_rate": self.sampling_rate,
            "is_simulated": self.is_simulated,
            "status": self.status,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
        }


class EegSample(db.Model):
    __tablename__ = "eeg_samples"
    __table_args__ = (
        db.Index("ix_eeg_samples_patient_ts", "patient_id", "timestamp"),
    )

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(
        db.Integer, db.ForeignKey("eeg_sessions.id"), nullable=False, index=True
    )
    patient_id = db.Column(
        db.Integer, db.ForeignKey("patient_profiles.id"), nullable=False, index=True
    )
    is_simulated = db.Column(db.Boolean, default=True, nullable=False)
    signal_quality = db.Column(db.Float, nullable=True)
    amplitude_uv = db.Column(db.Float, nullable=True)
    features_json = db.Column(db.JSON, nullable=False)
    timestamp = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    @classmethod
    def prune_expired(cls, retention_hours: int = 24) -> int:
        cutoff = utcnow() - timedelta(hours=max(1, retention_hours))
        deleted = cls.query.filter(cls.timestamp < cutoff).delete(synchronize_session=False)
        db.session.commit()
        return deleted
