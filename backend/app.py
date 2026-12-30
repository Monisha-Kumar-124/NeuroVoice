"""NeuroVoice Flask REST API application factory and entry point."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from flask import Flask, jsonify, send_from_directory
from werkzeug.exceptions import HTTPException

from config import REPO_ROOT, get_config
from extensions import cors, db, jwt
from init_db import init_database
from ml.model_manager import model_manager
from models import RevokedToken
from routes import ALL_BLUEPRINTS
from services import fail

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("neurovoice")


def create_app(config_name: str | None = None, seed_demo: bool = False) -> Flask:
    """Create and configure the NeuroVoice Flask application."""
    app = Flask(__name__)
    cfg = get_config(config_name)
    app.config.from_object(cfg)

    # Extensions
    db.init_app(app)
    jwt.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config.get("CORS_ORIGINS", ["*"])}},
        supports_credentials=False,
    )

    # Configure ML model manager directory
    model_manager.configure(app.config["MODELS_DIR"])

    # JWT token blocklist (supports real /api/auth/logout revocation)
    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(_jwt_header, jwt_payload) -> bool:
        jti = jwt_payload.get("jti")
        if not jti:
            return True
        return db.session.query(RevokedToken.id).filter_by(jti=jti).first() is not None

    @jwt.revoked_token_loader
    def revoked_token_callback(_jwt_header, _jwt_payload):
        return fail("Token has been revoked. Please log in again.", status_code=401)

    @jwt.expired_token_loader
    def expired_token_callback(_jwt_header, _jwt_payload):
        return fail("Token has expired. Please log in again.", status_code=401)

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        return fail(f"Invalid authentication token: {reason}", status_code=401)

    @jwt.unauthorized_loader
    def missing_token_callback(_reason):
        return fail("Authentication token is missing.", status_code=401)

    # Register blueprints
    for bp in ALL_BLUEPRINTS:
        app.register_blueprint(bp)

    # Optional same-origin Flutter Web bundle (e.g., Cloud Run single-service preview)
    static_web_dir = (REPO_ROOT / "static_web").resolve()

    @app.route("/", defaults={"subpath": ""})
    @app.route("/<path:subpath>")
    def serve_web(subpath: str):
        if subpath == "api" or subpath.startswith("api/"):
            return fail("API endpoint not found.", status_code=404)
        index_file = static_web_dir / "index.html"
        if not index_file.exists():
            return jsonify(
                {
                    "success": True,
                    "service": app.config.get("APP_NAME", "NeuroVoice API"),
                    "version": app.config.get("APP_VERSION", "2.0.0"),
                    "health": "/api/health",
                }
            )
        if subpath:
            candidate = (static_web_dir / subpath).resolve()
            if (
                candidate.is_file()
                and static_web_dir in candidate.parents
            ):
                return send_from_directory(static_web_dir, subpath)
        return send_from_directory(static_web_dir, "index.html")

    # Consistent JSON error handlers
    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        return fail(exc.description or exc.name, status_code=exc.code or 500)

    @app.errorhandler(ValueError)
    def handle_value_error(exc: ValueError):
        return fail(str(exc), status_code=400)

    @app.errorhandler(Exception)
    def handle_unexpected_error(exc: Exception):
        logger.exception("Unhandled server exception: %s", exc)
        return fail("An internal server error occurred.", status_code=500)

    # Initialize database schema
    init_database(app, seed_demo=seed_demo)

    # Log model availability cleanly without crashing if absent
    status = model_manager.status()
    if status["loaded"]:
        logger.info(
            "Loaded ML model '%s' (classes=%s, simulated=%s, clinically_validated=%s)",
            status["model_name"],
            status["classes"],
            status["is_simulated_data"],
            status["is_clinically_validated"],
        )
    else:
        logger.warning(
            "No trained ML model found in %s. Run 'python -m ml.train_model' to generate the demo model.",
            app.config["MODELS_DIR"],
        )

    return app


if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "0").strip().lower() in ("1", "true", "yes")
    seed_on_start = os.getenv("SEED_DEMO_ACCOUNTS", "1").strip().lower() in ("1", "true", "yes")

    application = create_app(seed_demo=seed_on_start)
    logger.info("Starting NeuroVoice API on http://%s:%s (debug=%s)", host, port, debug)
    application.run(host=host, port=port, debug=debug)
