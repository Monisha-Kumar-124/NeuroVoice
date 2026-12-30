"""Patient profile, dashboard summary, and caregiver linking routes."""

from __future__ import annotations

from flask import Blueprint, request

from eeg.device_manager import device_manager
from extensions import db
from ml.model_manager import model_manager
from models import (
    CaregiverPatientLink,
    CaregiverProfile,
    CommunicationHistory,
    User,
)
from services import (
    fail,
    get_current_patient,
    get_current_user,
    get_or_create_settings,
    ok,
    role_required,
)

patient_bp = Blueprint("patient", __name__, url_prefix="/api/patient")


@patient_bp.route("/profile", methods=["GET"])
@role_required("patient")
def get_profile():
    patient = get_current_patient()
    if patient is None:
        return fail("Patient profile not found.", status_code=404)

    caregivers = []
    for link in CaregiverPatientLink.query.filter_by(
        patient_id=patient.id, status="active"
    ).all():
        cg = db.session.get(CaregiverProfile, link.caregiver_id)
        if cg:
            caregivers.append(cg.to_dict())

    data = patient.to_dict()
    data["linked_caregivers"] = caregivers
    data["eeg_status"] = device_manager.get_status(patient.id)
    data["model_status"] = model_manager.status(patient.id)
    return ok(data)


@patient_bp.route("/profile", methods=["PUT"])
@role_required("patient")
def update_profile():
    user = get_current_user()
    patient = get_current_patient()
    if user is None or patient is None:
        return fail("Patient profile not found.", status_code=404)

    data = request.get_json(silent=True) or {}
    if "full_name" in data and str(data["full_name"]).strip():
        user.full_name = str(data["full_name"]).strip()[:150]
    if "phone" in data:
        patient_phone = str(data["phone"]).strip()[:40] if data["phone"] else None
        user.phone = patient_phone
    for field in (
        "date_of_birth",
        "condition_notes",
        "preferred_device_type",
        "electrode_config",
        "emergency_contact_name",
        "emergency_contact_phone",
        "avatar_url",
    ):
        if field in data:
            val = data[field]
            setattr(patient, field, str(val).strip() if val is not None and str(val).strip() else None)
    if "preferred_language" in data:
        lang = str(data["preferred_language"]).strip().lower()[:2]
        if lang not in ("en", "ta", "hi"):
            return fail("preferred_language must be one of: en, ta, hi.", status_code=400)
        patient.preferred_language = lang
        settings = get_or_create_settings(user.id)
        settings.language = lang

    db.session.commit()
    return ok(patient.to_dict(), message="Patient profile updated.")


@patient_bp.route("/dashboard", methods=["GET"])
@role_required("patient")
def dashboard():
    patient = get_current_patient()
    if patient is None:
        return fail("Patient profile not found.", status_code=404)

    recent_comms = (
        CommunicationHistory.query.filter_by(patient_id=patient.id)
        .order_by(CommunicationHistory.created_at.desc())
        .limit(8)
        .all()
    )
    links = CaregiverPatientLink.query.filter_by(
        patient_id=patient.id, status="active"
    ).all()
    caregivers = []
    for link in links:
        cg = db.session.get(CaregiverProfile, link.caregiver_id)
        if cg:
            caregivers.append(
                {
                    "id": cg.id,
                    "full_name": cg.user.full_name if cg.user else None,
                    "email": cg.user.email if cg.user else None,
                    "relationship": cg.relationship,
                }
            )

    last_comm = recent_comms[0].to_dict() if recent_comms else None
    total_comms = CommunicationHistory.query.filter_by(patient_id=patient.id).count()
    return ok(
        {
            "patient": patient.to_dict(),
            "eeg_status": device_manager.get_status(patient.id),
            "model_status": model_manager.status(patient.id),
            "linked_caregivers": caregivers,
            "last_communication": last_comm,
            "recent_communications": [c.to_dict() for c in recent_comms],
            "total_communications": total_comms,
        }
    )


@patient_bp.route("/caregivers/link", methods=["POST"])
@role_required("patient")
def link_caregiver():
    patient = get_current_patient()
    if patient is None:
        return fail("Patient profile not found.", status_code=404)

    data = request.get_json(silent=True) or {}
    cg_email = str(data.get("caregiver_email", "")).strip().lower()
    if not cg_email:
        return fail("caregiver_email is required.", status_code=400)

    cg_user = User.query.filter_by(email=cg_email, role="caregiver").first()
    if cg_user is None or cg_user.caregiver_profile is None:
        return fail("No caregiver account found with that email.", status_code=404)

    cg_profile = cg_user.caregiver_profile
    existing = CaregiverPatientLink.query.filter_by(
        caregiver_id=cg_profile.id, patient_id=patient.id
    ).first()
    if existing:
        existing.status = "active"
    else:
        db.session.add(
            CaregiverPatientLink(
                caregiver_id=cg_profile.id,
                patient_id=patient.id,
                status="active",
            )
        )
    db.session.commit()
    return ok(cg_profile.to_dict(), message="Caregiver linked successfully.", status_code=201)
