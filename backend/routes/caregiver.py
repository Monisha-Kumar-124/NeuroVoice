"""Caregiver dashboard, RBAC-protected patient monitoring, and notification routes."""

from __future__ import annotations

import re
import secrets
from datetime import datetime, timedelta, timezone

from flask import Blueprint, request
from flask_jwt_extended import create_access_token
from werkzeug.security import generate_password_hash

from eeg.device_manager import device_manager
from extensions import db
from models import (
    BedsidePairingCode,
    CaregiverPatientLink,
    CommunicationHistory,
    EmergencyNotification,
    PatientProfile,
    User,
)
from services import fail, get_current_caregiver, ok, role_required

caregiver_bp = Blueprint("caregiver", __name__, url_prefix="/api/caregiver")


def _active_patient_ids(caregiver_id: int) -> set[int]:
    links = CaregiverPatientLink.query.filter_by(
        caregiver_id=caregiver_id, status="active"
    ).all()
    return {link.patient_id for link in links}


@caregiver_bp.route("/patients", methods=["GET"])
@role_required("caregiver")
def list_patients():
    caregiver = get_current_caregiver()
    if caregiver is None:
        return fail("Caregiver profile not found.", status_code=404)

    links = CaregiverPatientLink.query.filter_by(
        caregiver_id=caregiver.id, status="active"
    ).all()
    patients_out = []
    for link in links:
        patient = db.session.get(PatientProfile, link.patient_id)
        if not patient:
            continue
        latest_comm = (
            CommunicationHistory.query.filter_by(patient_id=patient.id)
            .order_by(CommunicationHistory.created_at.desc())
            .first()
        )
        unread_count = EmergencyNotification.query.filter_by(
            caregiver_id=caregiver.id, patient_id=patient.id, status="unread"
        ).count()
        p_dict = patient.to_dict()
        p_dict["eeg_status"] = device_manager.get_status(patient.id)
        p_dict["latest_communication"] = latest_comm.to_dict() if latest_comm else None
        p_dict["unread_notifications"] = unread_count
        patients_out.append(p_dict)

    return ok({"patients": patients_out, "count": len(patients_out)})


@caregiver_bp.route("/patients/link", methods=["POST"])
@role_required("caregiver")
def link_patient():
    caregiver = get_current_caregiver()
    if caregiver is None:
        return fail("Caregiver profile not found.", status_code=404)

    data = request.get_json(silent=True) or {}
    patient_email = str(data.get("patient_email", "")).strip().lower()
    if not patient_email:
        return fail("patient_email is required.", status_code=400)

    patient_user = User.query.filter_by(email=patient_email, role="patient").first()
    if patient_user is None or patient_user.patient_profile is None:
        return fail("No patient account found with that email.", status_code=404)

    patient = patient_user.patient_profile
    existing = CaregiverPatientLink.query.filter_by(
        caregiver_id=caregiver.id, patient_id=patient.id
    ).first()
    if existing:
        existing.status = "active"
    else:
        db.session.add(
            CaregiverPatientLink(
                caregiver_id=caregiver.id, patient_id=patient.id, status="active"
            )
        )
    db.session.commit()
    return ok(patient.to_dict(), message="Patient linked successfully.", status_code=201)


@caregiver_bp.route("/patients/<int:patient_id>/history", methods=["GET"])
@role_required("caregiver")
def patient_history(patient_id: int):
    caregiver = get_current_caregiver()
    if caregiver is None:
        return fail("Caregiver profile not found.", status_code=404)

    if patient_id not in _active_patient_ids(caregiver.id):
        return fail("Access denied. You are not linked to this patient.", status_code=403)

    limit = min(200, max(1, int(request.args.get("limit", 50))))
    items = (
        CommunicationHistory.query.filter_by(patient_id=patient_id)
        .order_by(CommunicationHistory.created_at.desc())
        .limit(limit)
        .all()
    )
    return ok({"history": [i.to_dict() for i in items], "count": len(items)})


@caregiver_bp.route("/notifications", methods=["GET"])
@role_required("caregiver")
def list_notifications():
    caregiver = get_current_caregiver()
    if caregiver is None:
        return fail("Caregiver profile not found.", status_code=404)

    status_filter = request.args.get("status", "").strip().lower()
    query = EmergencyNotification.query.filter_by(caregiver_id=caregiver.id)
    if status_filter in ("unread", "acknowledged"):
        query = query.filter_by(status=status_filter)

    limit = min(200, max(1, int(request.args.get("limit", 50))))
    notifs = query.order_by(EmergencyNotification.created_at.desc()).limit(limit).all()
    unread_total = EmergencyNotification.query.filter_by(
        caregiver_id=caregiver.id, status="unread"
    ).count()
    return ok(
        {
            "notifications": [n.to_dict() for n in notifs],
            "unread_count": unread_total,
            "count": len(notifs),
        }
    )


@caregiver_bp.route("/notifications/<int:notif_id>/acknowledge", methods=["PUT"])
@role_required("caregiver")
def acknowledge_notification(notif_id: int):
    caregiver = get_current_caregiver()
    if caregiver is None:
        return fail("Caregiver profile not found.", status_code=404)

    notif = EmergencyNotification.query.filter_by(
        id=notif_id, caregiver_id=caregiver.id
    ).first()
    if notif is None:
        return fail("Notification not found.", status_code=404)

    notif.status = "acknowledged"
    notif.acknowledged_at = datetime.now(timezone.utc)
    db.session.commit()
    return ok(notif.to_dict(), message="Notification acknowledged.")


_PIN_RE = re.compile(r"^\d{4,8}$")


@caregiver_bp.route("/patients/<int:patient_id>/pairing-code", methods=["POST"])
@role_required("caregiver")
def create_pairing_code(patient_id: int):
    """Generate a one-time 6-digit pairing code for a patient's bedside device."""
    caregiver = get_current_caregiver()
    if caregiver is None:
        return fail("Caregiver profile not found.", status_code=404)

    if patient_id not in _active_patient_ids(caregiver.id):
        return fail("Access denied. You are not linked to this patient.", status_code=403)

    patient = db.session.get(PatientProfile, patient_id)
    if patient is None or patient.user is None:
        return fail("Patient not found.", status_code=404)

    data = request.get_json(silent=True) or {}
    exit_pin = str(data.get("exit_pin") or "1234").strip()
    if not _PIN_RE.match(exit_pin):
        return fail("Caregiver exit PIN must be 4 to 8 digits.", status_code=400)
    device_label = str(data.get("device_label") or "Patient Bedside Device").strip()[:100]

    # Generate a unique 6-digit numeric pairing code
    code = ""
    for _ in range(10):
        candidate = f"{secrets.randbelow(900000) + 100000}"
        if BedsidePairingCode.query.filter_by(code=candidate).first() is None:
            code = candidate
            break
    if not code:
        return fail("Could not generate pairing code. Please retry.", status_code=500)

    ttl_seconds = 15 * 60
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)
    pin_hash = generate_password_hash(exit_pin)

    pairing = BedsidePairingCode(
        code=code,
        patient_id=patient.id,
        caregiver_id=caregiver.id,
        device_label=device_label,
        exit_pin_hash=pin_hash,
        expires_at=expires_at,
    )
    patient.bedside_exit_pin_hash = pin_hash
    db.session.add(pairing)
    db.session.commit()

    return ok(
        {
            "code": code,
            "expires_at": expires_at.isoformat(),
            "expires_in_seconds": ttl_seconds,
            "patient_id": patient.id,
            "patient_name": patient.user.full_name,
            "device_label": device_label,
        },
        message="Pairing code generated. Enter it once on the patient's bedside device.",
        status_code=201,
    )


@caregiver_bp.route("/patients/<int:patient_id>/launch-bedside", methods=["POST"])
@role_required("caregiver")
def launch_bedside(patient_id: int):
    """Switch the caregiver's current device directly into hands-free Bedside Mode."""
    caregiver = get_current_caregiver()
    if caregiver is None:
        return fail("Caregiver profile not found.", status_code=404)

    if patient_id not in _active_patient_ids(caregiver.id):
        return fail("Access denied. You are not linked to this patient.", status_code=403)

    patient = db.session.get(PatientProfile, patient_id)
    if patient is None or patient.user is None:
        return fail("Patient not found.", status_code=404)

    data = request.get_json(silent=True) or {}
    exit_pin = str(data.get("exit_pin") or "1234").strip()
    if not _PIN_RE.match(exit_pin):
        return fail("Caregiver exit PIN must be 4 to 8 digits.", status_code=400)
    device_label = str(data.get("device_label") or "Bedside Tablet").strip()[:100]

    patient.set_bedside_pin(exit_pin)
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
        message="Bedside mode activated for patient.",
    )
