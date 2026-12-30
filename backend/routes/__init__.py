"""Register all NeuroVoice API blueprints."""

from routes.auth import auth_bp
from routes.calibration import calibration_bp
from routes.caregiver import caregiver_bp
from routes.communication import communication_bp, neuro_bp, voice_bp
from routes.eeg import eeg_bp
from routes.health import health_bp
from routes.patient import patient_bp
from routes.predict import predict_bp
from routes.settings import settings_bp

ALL_BLUEPRINTS = [
    health_bp,
    auth_bp,
    patient_bp,
    eeg_bp,
    calibration_bp,
    predict_bp,
    communication_bp,
    voice_bp,
    neuro_bp,
    caregiver_bp,
    settings_bp,
]
