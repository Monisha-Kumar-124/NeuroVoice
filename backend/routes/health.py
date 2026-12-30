"""Health-check endpoint blueprint."""

from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, current_app
from sqlalchemy import text

from extensions import db
from ml.model_manager import model_manager
from services import ok

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.route("/health", methods=["GET"])
def health_check():
    db_ok = True
    db_error = None
    try:
        db.session.execute(text("SELECT 1"))
    except Exception as exc:
        db_ok = False
        db_error = str(exc)

    model_info = model_manager.status()
    return ok(
        {
            "service": current_app.config.get("APP_NAME", "NeuroVoice API"),
            "version": current_app.config.get("APP_VERSION", "2.0.0"),
            "status": "healthy" if db_ok else "degraded",
            "database": {"connected": db_ok, "error": db_error},
            "model": model_info,
            "server_time": datetime.now(timezone.utc).isoformat(),
            "disclaimer": "Demo model uses simulated EEG data and is not clinically validated.",
        },
        message="NeuroVoice API is running.",
        status_code=200 if db_ok else 503,
    )
