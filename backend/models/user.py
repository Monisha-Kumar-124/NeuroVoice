"""User, PatientProfile, CaregiverProfile, CaregiverPatientLink, and RevokedToken models."""

from __future__ import annotations

from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(150), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(32), nullable=False, index=True)  # "patient" | "caregiver"
    phone = db.Column(db.String(40), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    patient_profile = db.relationship(
        "PatientProfile", backref="user", uselist=False, cascade="all, delete-orphan"
    )
    caregiver_profile = db.relationship(
        "CaregiverProfile", backref="user", uselist=False, cascade="all, delete-orphan"
    )
    settings = db.relationship(
        "UserSettings", backref="user", uselist=False, cascade="all, delete-orphan"
    )

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "email": self.email,
            "full_name": self.full_name,
            "role": self.role,
            "phone": self.phone,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PatientProfile(db.Model):
    __tablename__ = "patient_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False, index=True)
    date_of_birth = db.Column(db.String(20), nullable=True)
    condition_notes = db.Column(db.Text, nullable=True)
    preferred_language = db.Column(db.String(10), default="en", nullable=False)
    preferred_device_type = db.Column(db.String(40), default="simulated", nullable=False)
    electrode_config = db.Column(db.String(64), default="FP1,FP2,A1", nullable=False)
    emergency_contact_name = db.Column(db.String(150), nullable=True)
    emergency_contact_phone = db.Column(db.String(40), nullable=True)
    avatar_url = db.Column(db.String(500), nullable=True)
    is_calibrated = db.Column(db.Boolean, default=False, nullable=False)
    last_communication_at = db.Column(db.DateTime(timezone=True), nullable=True)
    last_intent = db.Column(db.String(40), nullable=True)
    neuroplasticity_progress = db.Column(db.Float, default=0.0, nullable=False)
    bedside_exit_pin_hash = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    def set_bedside_pin(self, raw_pin: str) -> None:
        self.bedside_exit_pin_hash = generate_password_hash(raw_pin)

    def check_bedside_pin(self, raw_pin: str) -> bool:
        if not self.bedside_exit_pin_hash:
            return False
        return check_password_hash(self.bedside_exit_pin_hash, raw_pin)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "full_name": self.user.full_name if self.user else None,
            "email": self.user.email if self.user else None,
            "phone": self.user.phone if self.user else None,
            "date_of_birth": self.date_of_birth,
            "condition_notes": self.condition_notes,
            "preferred_language": self.preferred_language,
            "preferred_device_type": self.preferred_device_type,
            "electrode_config": self.electrode_config,
            "emergency_contact_name": self.emergency_contact_name,
            "emergency_contact_phone": self.emergency_contact_phone,
            "avatar_url": self.avatar_url,
            "is_calibrated": self.is_calibrated,
            "has_bedside_pin": bool(self.bedside_exit_pin_hash),
            "last_communication_at": (
                self.last_communication_at.isoformat() if self.last_communication_at else None
            ),
            "last_intent": self.last_intent,
            "neuroplasticity_progress": round(float(self.neuroplasticity_progress or 0.0), 2),
        }


class CaregiverProfile(db.Model):
    __tablename__ = "caregiver_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False, index=True)
    relationship = db.Column(db.String(80), nullable=True)
    organization = db.Column(db.String(150), nullable=True)
    license_number = db.Column(db.String(100), nullable=True)
    notify_on_emergency = db.Column(db.Boolean, default=True, nullable=False)
    notify_on_pain = db.Column(db.Boolean, default=True, nullable=False)
    notify_on_help = db.Column(db.Boolean, default=True, nullable=False)
    notify_on_all_intents = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "full_name": self.user.full_name if self.user else None,
            "email": self.user.email if self.user else None,
            "phone": self.user.phone if self.user else None,
            "relationship": self.relationship,
            "organization": self.organization,
            "license_number": self.license_number,
            "notify_on_emergency": self.notify_on_emergency,
            "notify_on_pain": self.notify_on_pain,
            "notify_on_help": self.notify_on_help,
            "notify_on_all_intents": self.notify_on_all_intents,
        }


class CaregiverPatientLink(db.Model):
    __tablename__ = "caregiver_patient_links"
    __table_args__ = (
        db.UniqueConstraint("caregiver_id", "patient_id", name="uq_caregiver_patient"),
    )

    id = db.Column(db.Integer, primary_key=True)
    caregiver_id = db.Column(
        db.Integer, db.ForeignKey("caregiver_profiles.id"), nullable=False, index=True
    )
    patient_id = db.Column(
        db.Integer, db.ForeignKey("patient_profiles.id"), nullable=False, index=True
    )
    status = db.Column(db.String(20), default="active", nullable=False)  # active | revoked
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    caregiver = db.relationship("CaregiverProfile", backref="patient_links")
    patient = db.relationship("PatientProfile", backref="caregiver_links")


class RevokedToken(db.Model):
    __tablename__ = "revoked_tokens"

    id = db.Column(db.Integer, primary_key=True)
    jti = db.Column(db.String(64), unique=True, nullable=False, index=True)
    revoked_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class BedsidePairingCode(db.Model):
    """One-time pairing code issued by a linked caregiver to activate Bedside Mode."""

    __tablename__ = "bedside_pairing_codes"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(12), unique=True, nullable=False, index=True)
    patient_id = db.Column(
        db.Integer, db.ForeignKey("patient_profiles.id"), nullable=False, index=True
    )
    caregiver_id = db.Column(
        db.Integer, db.ForeignKey("caregiver_profiles.id"), nullable=False, index=True
    )
    device_label = db.Column(db.String(100), default="Patient Bedside Device", nullable=False)
    exit_pin_hash = db.Column(db.String(255), nullable=False)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    used_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    patient = db.relationship("PatientProfile", backref="pairing_codes")
    caregiver = db.relationship("CaregiverProfile", backref="issued_pairing_codes")
