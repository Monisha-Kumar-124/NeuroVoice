"""Real-time intent prediction with confidence gating and safety checks."""

from __future__ import annotations

import numpy as np

from ml.feature_engineering import build_feature_dataframe, normalize_intent_label
from ml.model_manager import ModelNotLoadedError, model_manager


def predict_intent(
    features: dict[str, float | None],
    patient_id: int | None = None,
    confidence_threshold: float = 0.65,
    emergency_threshold: float = 0.80,
    require_confirmation_setting: bool = True,
) -> dict:
    """Classify a single NeuralPrint feature dictionary safely.

    Never returns a fabricated confidence of 1.0 when probabilities are unavailable.
    Never auto-confirms uncertain predictions or emergencies.
    """
    bundle = model_manager.get_active_model(patient_id=patient_id)
    if bundle is None:
        raise ModelNotLoadedError(
            "No trained classification model is loaded. "
            "Run 'python -m ml.train_model' or complete brain calibration first."
        )

    pipeline = bundle["pipeline"]
    X = build_feature_dataframe([features])

    if not hasattr(pipeline, "predict_proba"):
        raise RuntimeError("Loaded model does not support calibrated probability output.")

    proba = np.asarray(pipeline.predict_proba(X)[0], dtype=np.float64)
    classes = [normalize_intent_label(c) for c in bundle.get("classes", [])]
    if not classes and hasattr(pipeline, "classes_"):
        classes = [normalize_intent_label(c) for c in pipeline.classes_]

    top_idx = int(np.argmax(proba))
    top_intent = classes[top_idx] if top_idx < len(classes) else str(pipeline.predict(X)[0])
    confidence = float(np.clip(proba[top_idx], 0.0, 1.0))

    # Sorted probability breakdown
    sorted_indices = np.argsort(proba)[::-1]
    probabilities = {
        classes[i]: round(float(proba[i]), 4)
        for i in sorted_indices
        if i < len(classes)
    }

    is_uncertain = confidence < float(confidence_threshold)
    is_emergency_candidate = top_intent == "emergency"
    meets_emergency_threshold = (not is_emergency_candidate) or (
        confidence >= float(emergency_threshold)
    )

    if is_uncertain or (is_emergency_candidate and not meets_emergency_threshold):
        predicted_intent = "uncertain"
        requires_confirmation = True
    else:
        predicted_intent = top_intent
        requires_confirmation = bool(
            require_confirmation_setting or is_emergency_candidate or top_intent in ("pain", "help")
        )

    return {
        "predicted_intent": predicted_intent,
        "top_candidate": top_intent,
        "confidence": round(confidence, 4),
        "confidence_threshold": round(float(confidence_threshold), 4),
        "emergency_threshold": round(float(emergency_threshold), 4),
        "is_uncertain": bool(predicted_intent == "uncertain"),
        "requires_confirmation": bool(requires_confirmation),
        "probabilities": probabilities,
        "model_used": bundle.get("model_name"),
        "is_personalized_model": bool(bundle.get("patient_id") is not None),
        "is_simulated_model_data": bool(bundle.get("is_simulated_data", True)),
        "is_clinically_validated": bool(bundle.get("is_clinically_validated", False)),
    }
