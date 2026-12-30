"""Configuration classes for the NeuroVoice Flask backend."""

from __future__ import annotations

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent
REPO_ROOT = BACKEND_DIR.parent

load_dotenv(BACKEND_DIR / ".env")


def _resolve_path(value: str | None, default: Path) -> Path:
    if not value:
        return default.resolve()
    p = Path(value)
    if not p.is_absolute():
        p = (BACKEND_DIR / p).resolve()
    return p


class BaseConfig:
    """Shared base configuration."""

    APP_NAME = "NeuroVoice API"
    APP_VERSION = "2.0.0"

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-neurovoice-secret-change-in-production")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-neurovoice-jwt-secret-change-in-production")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        hours=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES_HOURS", "24"))
    )
    JWT_ERROR_MESSAGE_KEY = "error"

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

    JSON_AS_ASCII = False  # Preserve UTF-8 for Tamil and Hindi responses
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB

    CORS_ORIGINS = [
        o.strip()
        for o in os.getenv("CORS_ORIGINS", "*").split(",")
        if o.strip()
    ]

    EEG_SAMPLE_RETENTION_HOURS = int(os.getenv("EEG_SAMPLE_RETENTION_HOURS", "24"))
    EEG_DEFAULT_SAMPLING_RATE = float(os.getenv("EEG_DEFAULT_SAMPLING_RATE", "256.0"))
    EEG_NOTCH_FREQ = float(os.getenv("EEG_NOTCH_FREQ", "50.0"))

    DEFAULT_CONFIDENCE_THRESHOLD = float(os.getenv("DEFAULT_CONFIDENCE_THRESHOLD", "0.65"))
    EMERGENCY_CONFIDENCE_THRESHOLD = float(os.getenv("EMERGENCY_CONFIDENCE_THRESHOLD", "0.80"))

    VOICE_CLONING_PROVIDER = os.getenv("VOICE_CLONING_PROVIDER", "none").strip().lower()
    VOICE_CLONING_API_URL = os.getenv("VOICE_CLONING_API_URL", "").strip()
    VOICE_CLONING_API_KEY = os.getenv("VOICE_CLONING_API_KEY", "").strip()

    MODELS_DIR = str(_resolve_path(os.getenv("MODELS_DIR"), REPO_ROOT / "models"))
    DATASET_DIR = str(_resolve_path(os.getenv("DATASET_DIR"), REPO_ROOT / "dataset" / "sample"))


def _default_sqlite_uri() -> str:
    if os.getenv("K_SERVICE"):
        return "sqlite:////tmp/neurovoice.db"
    return f"sqlite:///{(BACKEND_DIR / 'instance' / 'neurovoice.db').as_posix()}"


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL") or _default_sqlite_uri()


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    SQLALCHEMY_ENGINE_OPTIONS = {}


class ProductionConfig(BaseConfig):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "")
    SECRET_KEY = os.getenv("SECRET_KEY", "")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(config_name: str | None = None):
    env = (config_name or os.getenv("FLASK_ENV", "development")).strip().lower()
    return CONFIG_MAP.get(env, DevelopmentConfig)
