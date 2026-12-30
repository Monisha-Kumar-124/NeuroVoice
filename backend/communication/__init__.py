"""Communication, translation, voice synthesis, and neuroplasticity package."""

from communication.intent_engine import (
    get_all_translations,
    get_intent_priority,
    intent_to_sentence,
    normalize_intent,
    normalize_language,
)
from communication.neuroplasticity import evaluate_feedback
from communication.translations import INTENT_LABELS, SUPPORTED_LANGUAGES, TRANSLATIONS
from communication.voice_engine import ConsentRequiredError, VoiceSynthesisEngine

__all__ = [
    "SUPPORTED_LANGUAGES",
    "TRANSLATIONS",
    "INTENT_LABELS",
    "normalize_intent",
    "normalize_language",
    "intent_to_sentence",
    "get_intent_priority",
    "get_all_translations",
    "VoiceSynthesisEngine",
    "ConsentRequiredError",
    "evaluate_feedback",
]
