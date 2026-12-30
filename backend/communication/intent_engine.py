"""Intent normalization, priority classification, and localized sentence generation."""

from __future__ import annotations

from communication.translations import INTENT_LABELS, SUPPORTED_LANGUAGES, TRANSLATIONS
from ml.feature_engineering import normalize_intent_label

INTENT_PRIORITIES: dict[str, tuple[int, str]] = {
    "emergency": (1, "critical"),
    "pain": (2, "high"),
    "help": (3, "high"),
    "restroom": (4, "normal"),
    "thirst": (4, "normal"),
    "food": (4, "normal"),
    "yes": (5, "low"),
    "no": (5, "low"),
    "uncertain": (5, "low"),
}


def normalize_intent(intent: str) -> str:
    return normalize_intent_label(intent)


def normalize_language(language: str | None) -> str:
    code = str(language or "en").strip().lower()[:2]
    return code if code in SUPPORTED_LANGUAGES else "en"


def intent_to_sentence(intent: str, language: str = "en") -> str:
    norm_intent = normalize_intent(intent)
    norm_lang = normalize_language(language)
    lang_map = TRANSLATIONS.get(norm_lang, TRANSLATIONS["en"])
    if norm_intent in lang_map:
        return lang_map[norm_intent]
    return TRANSLATIONS["en"].get(norm_intent, f"Recognized intent: {norm_intent}.")


def get_intent_priority(intent: str) -> dict:
    norm_intent = normalize_intent(intent)
    rank, label = INTENT_PRIORITIES.get(norm_intent, (5, "normal"))
    return {"rank": rank, "label": label}


def get_all_translations() -> dict:
    return {
        "supported_languages": SUPPORTED_LANGUAGES,
        "sentences": TRANSLATIONS,
        "labels": INTENT_LABELS,
    }
