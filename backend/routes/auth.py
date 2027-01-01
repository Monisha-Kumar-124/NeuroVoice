"""Authentication routes: register, login, logout (token revocation), and current user."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from flask import Blueprint, request
from flask_jwt_extended import create_access_token, get_jwt, jwt_required

from extensions import db
from models import (
    BedsidePairingCode,
    CaregiverProfile,
    PatientProfile,
    RevokedToken,
    User,
    UserSettings,
)
from services import fail, get_current_patient, get_current_user, ok, role_required

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_password(password: str) -> str | None:
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", password):
        return "Password must contain at least one letter."
    if not re.search(r"\d", password):
        return "Password must contain at least one digit."
    return None


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    full_name = str(data.get("full_name", "")).strip()
    password = str(data.get("password", ""))
    role = str(data.get("role", "patient")).strip().lower()
    phone = str(data.get("phone", "")).strip() or None
    preferred_language = str(data.get("preferred_language", "en")).strip().lower()[:2]
    if preferred_language not in ("en", "ta", "hi"):
        preferred_language = "en"

    if not EMAIL_RE.match(email):
        return fail("Please provide a valid email address.", status_code=400)
    if len(full_name) < 2:
        return fail("Full name must be at least 2 characters.", status_code=400)
    if role not in ("patient", "caregiver"):
        return fail("Role must be either 'patient' or 'caregiver'.", status_code=400)
    pw_err = _validate_password(password)
    if pw_err:
        return fail(pw_err, status_code=400)

    if User.query.filter_by(email=email).first() is not None:
        return fail("An account with this email already exists.", status_code=409)

    user = User(email=email, full_name=full_name, role=role, phone=phone)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    if role == "patient":
        profile = PatientProfile(
            user_id=user.id,
            preferred_language=preferred_language,
            condition_notes=str(data.get("condition_notes", "")).strip() or None,
            emergency_contact_name=str(data.get("emergency_contact_name", "")).strip() or None,
            emergency_contact_phone=str(data.get("emergency_contact_phone", "")).strip() or None,
        )
        db.session.add(profile)
    else:
        profile = CaregiverProfile(
            user_id=user.id,
            relationship=str(data.get("relationship", "")).strip() or None,
            organization=str(data.get("organization", "")).strip() or None,
        )
        db.session.add(profile)

    settings = UserSettings(user_id=user.id, language=preferred_language)
    db.session.add(settings)
    db.session.commit()

    token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role, "email": user.email},
    )
    return ok(
        {
            "access_token": token,
            "user": user.to_dict(),
            "profile": profile.to_dict(),
        },
        message="Account registered successfully.",
        status_code=201,
    )


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return fail("Email and password are required.", status_code=400)

    user = User.query.filter_by(email=email).first()
    if user is None or not user.check_password(password):
        return fail("Invalid email or password.", status_code=401)
    if not user.is_active:
        return fail("This account is disabled.", status_code=403)

    profile = (
        user.patient_profile if user.role == "patient" else user.caregiver_profile
    )
    token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role, "email": user.email},
    )
    return ok(
        {
            "access_token": token,
            "user": user.to_dict(),
            "profile": profile.to_dict() if profile else None,
        },
        message="Login successful.",
    )


@auth_bp.route("/logout", methods=["POST"])
@jwt_required()
def logout():
    jwt_payload = get_jwt()
    jti = jwt_payload.get("jti")
    if jti and RevokedToken.query.filter_by(jti=jti).first() is None:
        db.session.add(RevokedToken(jti=jti))
        db.session.commit()
    return ok(message="Logged out successfully.")


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    user = get_current_user()
    if user is None:
        return fail("User not found.", status_code=404)
    profile = user.patient_profile if user.role == "patient" else user.caregiver_profile
    return ok(
        {
            "user": user.to_dict(),
            "profile": profile.to_dict() if profile else None,
        }
    )


@auth_bp.route("/pair-bedside", methods=["POST"])
def pair_bedside():
    """Pair a dedicated patient bedside device using a caregiver-issued 6-digit code."""
    data = request.get_json(silent=True) or {}
    code = str(data.get("code", "")).strip()
    if not re.fullmatch(r"\d{6}", code):
        return fail("Please enter a valid 6-digit pairing code.", status_code=400)

    pairing = BedsidePairingCode.query.filter_by(code=code).first()
    if pairing is None:
        return fail("Invalid pairing code.", status_code=404)
    if pairing.used_at is not None:
        return fail("This pairing code has already been used.", status_code=400)

    now = datetime.now(timezone.utc)
    expires_at = pairing.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < now:
        return fail("This pairing code has expired. Generate a new code from the Caregiver Dashboard.", status_code=400)

    patient = db.session.get(PatientProfile, pairing.patient_id)
    if patient is None or patient.user is None or not patient.user.is_active:
        return fail("Patient account is unavailable.", status_code=404)

    device_label = str(data.get("device_label") or pairing.device_label or "Patient Bedside Device").strip()[:100]
    pairing.used_at = now
    pairing.device_label = device_label
    patient.bedside_exit_pin_hash = pairing.exit_pin_hash
    db.session.commit()

    token = create_access_token(
        identity=str(patient.user.id),
        expires_delta=timedelta(days=30),
        additional_claims={
            "role": "patient",
            "email": patient.user.email,
            "bedside_mode": True,
            "device_label": device_label,
        },
    )
    return ok(
        {
            "access_token": token,
            "bedside_mode": True,
            "device_label": device_label,
            "user": patient.user.to_dict(),
            "profile": patient.to_dict(),
        },
        message="Bedside device paired successfully. Ready for hands-free communication.",
    )


@auth_bp.route("/verify-bedside-pin", methods=["POST"])
@role_required("patient")
def verify_bedside_pin():
    """Verify the caregiver exit PIN before leaving Bedside Mode or changing settings."""
    patient = get_current_patient()
    if patient is None:
        return fail("Patient profile not found.", status_code=404)

    data = request.get_json(silent=True) or {}
    pin = str(data.get("pin", "")).strip()
    if not pin:
        return fail("Caregiver PIN is required.", status_code=400)

    if not patient.check_bedside_pin(pin):
        return fail("Invalid caregiver PIN.", status_code=403)

    return ok({"verified": True}, message="Caregiver PIN verified.")
