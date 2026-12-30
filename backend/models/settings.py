"""User settings and ML model metadata SQLAlchemy models."""

from __future__ import annotations

from datetime import datetime, timezone

from extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UserSettings(db.Model):
    __tablename__ = "user_settings"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False, index=True)
    language = db.Column(db.String(10), default="en", nullable=False)
    confidence_threshold = db.Column(db.Float, default=0.65, nullable=False)
    emergency_threshold = db.Column(db.Float, default=0.80, nullable=False)
    require_confirmation = db.Column(db.Boolean, default=True, nullable=False)
    tts_voice = db.Column(db.String(100), default="default", nullable=False)
    tts_rate = db.Column(db.Float, default=0.5, nullable=False)
    tts_pitch = db.Column(db.Float, default=1.0, nullable=False)
    tts_volume = db.Column(db.Float, default=1.0, nullable=False)
    voice_cloning_enabled = db.Column(db.Boolean, default=False, nullable=False)
    voice_cloning_consent = db.Column(db.Boolean, default=False, nullable=False)
    voice_cloning_consent_at = db.Column(db.DateTime(timezone=True), nullable=True)
    neuroplasticity_visual = db.Column(db.Boolean, default=True, nullable=False)
    neuroplasticity_audio = db.Column(db.Boolean, default=True, nullable=False)
    neuroplasticity_vibration = db.Column(db.Boolean, default=False, nullable=False)
    notch_frequency = db.Column(db.Float, default=50.0, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            "language": self.language,
            "confidence_threshold": round(float(self.confidence_threshold), 2),
            "emergency_threshold": round(float(self.emergency_threshold), 2),
            "require_confirmation": self.require_confirmation,
            "tts_voice": self.tts_voice,
            "tts_rate": round(float(self.tts_rate), 2),
            "tts_pitch": round(float(self.tts_pitch), 2),
            "tts_volume": round(float(self.tts_volume), 2),
            "voice_cloning_enabled": self.voice_cloning_enabled,
            "voice_cloning_consent": self.voice_cloning_consent,
            "voice_cloning_consent_at": (
                self.voice_cloning_consent_at.isoformat() if self.voice_cloning_consent_at else None
            ),
            "neuroplasticity_visual": self.neuroplasticity_visual,
            "neuroplasticity_audio": self.neuroplasticity_audio,
            "neuroplasticity_vibration": self.neuroplasticity_vibration,
            "notch_frequency": float(self.notch_frequency),
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class ModelMetadata(db.Model):
    __tablename__ = "model_metadata"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(
        db.Integer, db.ForeignKey("patient_profiles.id"), nullable=True, index=True
    )  # NULL = shared demo model
    model_name = db.Column(db.String(120), nullable=False)
    algorithm = db.Column(db.String(60), default="RandomForest", nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    feature_names = db.Column(db.JSON, nullable=False)
    classes = db.Column(db.JSON, nullable=False)
    is_simulated_data = db.Column(db.Boolean, default=True, nullable=False)
    is_clinically_validated = db.Column(db.Boolean, default=False, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    accuracy = db.Column(db.Float, nullable=True)
    macro_f1 = db.Column(db.Float, nullable=True)
    metrics_json = db.Column(db.JSON, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "model_name": self.model_name,
            "algorithm": self.algorithm,
            "classes": self.classes,
            "feature_count": len(self.feature_names or []),
            "is_simulated_data": self.is_simulated_data,
            "is_clinically_validated": self.is_clinically_validated,
            "is_active": self.is_active,
            "accuracy": round(float(self.accuracy), 4) if self.accuracy is not None else None,
            "macro_f1": round(float(self.macro_f1), 4) if self.macro_f1 is not None else None,
            "metrics_json": self.metrics_json,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
