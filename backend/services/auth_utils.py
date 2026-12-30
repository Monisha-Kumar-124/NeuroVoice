"""Authentication and role-based access control decorators."""

from __future__ import annotations

from functools import wraps

from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from models import CaregiverProfile, PatientProfile, User, UserSettings
from services.responses import fail


def get_current_user() -> User | None:
    identity = get_jwt_identity()
    if identity is None:
        return None
    try:
        user_id = int(identity)
    except (TypeError, ValueError):
        return None
    from extensions import db
    return db.session.get(User, user_id)


def get_current_patient() -> PatientProfile | None:
    user = get_current_user()
    if not user or user.role != "patient":
        return None
    return PatientProfile.query.filter_by(user_id=user.id).first()


def get_current_caregiver() -> CaregiverProfile | None:
    user = get_current_user()
    if not user or user.role != "caregiver":
        return None
    return CaregiverProfile.query.filter_by(user_id=user.id).first()


def get_or_create_settings(user_id: int) -> UserSettings:
    from extensions import db

    settings = UserSettings.query.filter_by(user_id=user_id).first()
    if settings is None:
        settings = UserSettings(user_id=user_id)
        db.session.add(settings)
        db.session.commit()
    return settings


def role_required(*allowed_roles: str):
    """Decorator enforcing valid JWT and matching user role."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user = get_current_user()
            if user is None or not user.is_active:
                return fail("Authentication required.", status_code=401)
            if allowed_roles and user.role not in allowed_roles:
                return fail(
                    f"Access denied. Required role: {', '.join(allowed_roles)}.",
                    status_code=403,
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator
