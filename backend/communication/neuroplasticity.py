"""Neuroplasticity-inspired contingent multimodal feedback module.

Implements the feedback delivery logic described in the NeuroVoice+ research paper:
- Trigger condition: confidence > 0.7 AND signal_quality > 0.6
- Intent-specific patterns:
    * emergency / pain: 5 pulses, 800 Hz urgent tone, base intensity 1.0
    * thirst / food / restroom / help: 3 pulses, 400 Hz calm tone, base intensity 0.7
    * yes / no: 1 pulse, 200 Hz confirmatory tone, base intensity 0.4
- Scaled intensity = base_intensity * min(1.0, confidence * signal_quality)
- Session progress increment: +5% (capped at 100%)

NOTE: This module provides user-facing engagement and training feedback only.
It does NOT claim clinically proven neuroplasticity or neurological recovery.
"""

from __future__ import annotations

from ml.feature_engineering import normalize_intent_label

CONFIDENCE_TRIGGER = 0.70
QUALITY_TRIGGER = 0.60
PROGRESS_STEP = 5.0

FEEDBACK_PATTERNS: dict[str, dict] = {
    "emergency": {
        "category": "urgent",
        "vibration_pulses": 5,
        "tone_frequency_hz": 800,
        "tone_label": "urgent_tone",
        "base_intensity": 1.0,
    },
    "pain": {
        "category": "urgent",
        "vibration_pulses": 5,
        "tone_frequency_hz": 800,
        "tone_label": "urgent_tone",
        "base_intensity": 1.0,
    },
    "thirst": {
        "category": "basic_need",
        "vibration_pulses": 3,
        "tone_frequency_hz": 400,
        "tone_label": "calm_tone",
        "base_intensity": 0.7,
    },
    "food": {
        "category": "basic_need",
        "vibration_pulses": 3,
        "tone_frequency_hz": 400,
        "tone_label": "calm_tone",
        "base_intensity": 0.7,
    },
    "restroom": {
        "category": "basic_need",
        "vibration_pulses": 3,
        "tone_frequency_hz": 400,
        "tone_label": "calm_tone",
        "base_intensity": 0.7,
    },
    "help": {
        "category": "basic_need",
        "vibration_pulses": 3,
        "tone_frequency_hz": 400,
        "tone_label": "calm_tone",
        "base_intensity": 0.7,
    },
    "yes": {
        "category": "binary",
        "vibration_pulses": 1,
        "tone_frequency_hz": 200,
        "tone_label": "confirmatory_tone",
        "base_intensity": 0.4,
    },
    "no": {
        "category": "binary",
        "vibration_pulses": 1,
        "tone_frequency_hz": 200,
        "tone_label": "confirmatory_tone",
        "base_intensity": 0.4,
    },
}


def evaluate_feedback(
    intent: str,
    confidence: float,
    signal_quality: float | None,
    current_progress: float = 0.0,
    visual_enabled: bool = True,
    audio_enabled: bool = True,
    vibration_enabled: bool = False,
) -> dict:
    """Compute contingent multimodal feedback parameters for a communication attempt."""
    norm_intent = normalize_intent_label(intent)
    conf = float(max(0.0, min(1.0, confidence)))
    qual = float(max(0.0, min(1.0, signal_quality if signal_quality is not None else 0.0)))
    progress_before = float(max(0.0, min(100.0, current_progress)))

    pattern = FEEDBACK_PATTERNS.get(norm_intent)
    triggered = bool(pattern is not None and conf > CONFIDENCE_TRIGGER and qual > QUALITY_TRIGGER)

    if not triggered or pattern is None:
        return {
            "triggered": False,
            "intent": norm_intent,
            "confidence": round(conf, 4),
            "signal_quality": round(qual, 4),
            "confidence_threshold": CONFIDENCE_TRIGGER,
            "quality_threshold": QUALITY_TRIGGER,
            "progress_before": round(progress_before, 2),
            "progress_after": round(progress_before, 2),
            "progress_delta": 0.0,
            "channels": {
                "visual": False,
                "audio": False,
                "vibration": False,
            },
            "message": "Keep focusing on the target intent to reach feedback threshold.",
            "clinical_disclaimer": (
                "Feedback supports training consistency and engagement only; "
                "it is not clinically proven to induce neuroplastic recovery."
            ),
        }

    intensity = round(float(pattern["base_intensity"] * min(1.0, conf * qual)), 4)
    progress_after = min(100.0, progress_before + PROGRESS_STEP)

    return {
        "triggered": True,
        "intent": norm_intent,
        "category": pattern["category"],
        "confidence": round(conf, 4),
        "signal_quality": round(qual, 4),
        "intensity": intensity,
        "vibration_pulses": pattern["vibration_pulses"] if vibration_enabled else 0,
        "planned_vibration_pulses": pattern["vibration_pulses"],
        "tone_frequency_hz": pattern["tone_frequency_hz"] if audio_enabled else None,
        "tone_label": pattern["tone_label"],
        "progress_before": round(progress_before, 2),
        "progress_after": round(progress_after, 2),
        "progress_delta": round(progress_after - progress_before, 2),
        "channels": {
            "visual": bool(visual_enabled),
            "audio": bool(audio_enabled),
            "vibration": bool(vibration_enabled),
        },
        "message": f"Good {norm_intent.upper()} signal! Contingent feedback delivered.",
        "clinical_disclaimer": (
            "Feedback supports training consistency and engagement only; "
            "it is not clinically proven to induce neuroplastic recovery."
        ),
    }
