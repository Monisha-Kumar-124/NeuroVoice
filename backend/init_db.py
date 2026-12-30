"""Database initialization, retention pruning, and optional dev demo seeding."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from extensions import db
from models import (
    CaregiverPatientLink,
    CaregiverProfile,
    EegSample,
    PatientProfile,
    User,
    UserSettings,
)


def init_database(app, seed_demo: bool = False) -> None:
    """Create tables and optionally seed clearly labeled dev demo accounts."""
    # Ensure SQLite parent directory exists
    uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if uri.startswith("sqlite:///") and not uri.endswith(":memory:"):
        db_path = Path(uri.replace("sqlite:///", "", 1))
        db_path.parent.mkdir(parents=True, exist_ok=True)

    with app.app_context():
        db.create_all()
        if seed_demo:
            _seed_demo_accounts()
        # Prune expired EEG samples on startup
        if not app.config.get("TESTING"):
            retention = int(app.config.get("EEG_SAMPLE_RETENTION_HOURS", 24))
            EegSample.prune_expired(retention_hours=retention)


def _seed_demo_accounts() -> None:
    demo_patient_password = os.getenv("DEMO_PATIENT_PASSWORD", "DemoPatient@123")
    demo_caregiver_password = os.getenv("DEMO_CAREGIVER_PASSWORD", "DemoCaregiver@123")

    patient_user = User.query.filter_by(email="patient@neurovoice.demo").first()
    if patient_user is None:
        patient_user = User(
            email="patient@neurovoice.demo",
            full_name="Aarav Kumar (Demo Patient)",
            role="patient",
            phone="+91-90000-00001",
        )
        patient_user.set_password(demo_patient_password)
        db.session.add(patient_user)
        db.session.flush()
        db.session.add(
            PatientProfile(
                user_id=patient_user.id,
                condition_notes="Demonstration patient profile (simulated EEG mode).",
                preferred_language="en",
                preferred_device_type="simulated",
                electrode_config="FP1,FP2,A1",
                emergency_contact_name="Priya Nair (Demo Caregiver)",
                emergency_contact_phone="+91-90000-00002",
            )
        )
        db.session.add(UserSettings(user_id=patient_user.id, language="en"))

    caregiver_user = User.query.filter_by(email="caregiver@neurovoice.demo").first()
    if caregiver_user is None:
        caregiver_user = User(
            email="caregiver@neurovoice.demo",
            full_name="Priya Nair (Demo Caregiver)",
            role="caregiver",
            phone="+91-90000-00002",
        )
        caregiver_user.set_password(demo_caregiver_password)
        db.session.add(caregiver_user)
        db.session.flush()
        db.session.add(
            CaregiverProfile(
                user_id=caregiver_user.id,
                relationship="Primary Caregiver",
                organization="NeuroVoice Demo Care Unit",
                notify_on_emergency=True,
                notify_on_pain=True,
                notify_on_help=True,
            )
        )
        db.session.add(UserSettings(user_id=caregiver_user.id, language="en"))

    db.session.flush()
    patient_profile = PatientProfile.query.filter_by(user_id=patient_user.id).first()
    caregiver_profile = CaregiverProfile.query.filter_by(user_id=caregiver_user.id).first()
    if patient_profile and caregiver_profile:
        existing_link = CaregiverPatientLink.query.filter_by(
            caregiver_id=caregiver_profile.id, patient_id=patient_profile.id
        ).first()
        if existing_link is None:
            db.session.add(
                CaregiverPatientLink(
                    caregiver_id=caregiver_profile.id,
                    patient_id=patient_profile.id,
                    status="active",
                )
            )
    db.session.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initialize the NeuroVoice database.")
    parser.add_argument(
        "--seed-demo",
        action="store_true",
        help="Seed demonstration patient and caregiver accounts for local development.",
    )
    args = parser.parse_args()

    from app import create_app

    application = create_app()
    init_database(application, seed_demo=args.seed_demo)
    print("Database initialized successfully.")
    if args.seed_demo:
        print("Demo accounts seeded: patient@neurovoice.demo and caregiver@neurovoice.demo")
