"""Shared ML constants, feature validation, and scikit-learn pipeline builders."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from eeg.feature_extraction import CANONICAL_FEATURE_NAMES

CANONICAL_INTENTS: list[str] = [
    "yes",
    "no",
    "thirst",
    "food",
    "restroom",
    "pain",
    "help",
    "emergency",
]

INTENT_ALIASES: dict[str, str] = {
    "hunger": "food",
    "water": "thirst",
}


def normalize_intent_label(raw_label: str) -> str:
    label = str(raw_label or "").strip().lower()
    return INTENT_ALIASES.get(label, label)


def build_feature_dataframe(records: list[dict]) -> pd.DataFrame:
    """Build a strictly ordered DataFrame matching CANONICAL_FEATURE_NAMES."""
    rows = []
    for rec in records:
        row = {}
        for name in CANONICAL_FEATURE_NAMES:
            val = rec.get(name)
            if val is None or val == "":
                row[name] = np.nan
            else:
                try:
                    fval = float(val)
                    row[name] = fval if np.isfinite(fval) else np.nan
                except (TypeError, ValueError):
                    row[name] = np.nan
        rows.append(row)
    return pd.DataFrame(rows, columns=CANONICAL_FEATURE_NAMES, dtype=np.float64)


def create_rf_pipeline(
    n_estimators: int = 200,
    random_state: int = 42,
    max_depth: int | None = None,
) -> Pipeline:
    """Build the standard NeuroVoice Random Forest classification pipeline."""
    return Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            (
                "clf",
                RandomForestClassifier(
                    n_estimators=n_estimators,
                    max_depth=max_depth,
                    class_weight="balanced",
                    random_state=random_state,
                    n_jobs=-1,
                ),
            ),
        ]
    )
