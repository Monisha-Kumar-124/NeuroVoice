"""Dataset generation (clearly labeled simulated data) and validated loading."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from eeg.acquisition import SimulatedEEGAdapter
from eeg.feature_extraction import CANONICAL_FEATURE_NAMES, extract_neuralprint_features
from eeg.preprocessing import preprocess_eeg_window
from ml.feature_engineering import CANONICAL_INTENTS, normalize_intent_label

REQUIRED_META_COLS = ["session_id", "subject_id", "is_simulated", "intent"]


def generate_simulated_dataset(
    output_csv: str | Path,
    sessions_per_intent: int = 12,
    windows_per_session: int = 10,
    duration_sec: float = 1.0,
    fs: float = 256.0,
    seed: int = 42,
) -> pd.DataFrame:
    """Generate a clearly labeled simulated NeuralPrint EEG dataset.

    Each session receives independent inter-session spectral drift so session-grouped
    evaluation reflects realistic generalization difficulty instead of leakage.
    This dataset is strictly for development and demonstration—NOT real clinical EEG.
    """
    rng = np.random.default_rng(seed)
    adapter = SimulatedEEGAdapter(sampling_rate=fs, seed=seed)
    adapter.connect()

    rows: list[dict] = []
    for intent in CANONICAL_INTENTS:
        for sess_idx in range(sessions_per_intent):
            subject_id = f"SIM_SUBJ_{(sess_idx % 4) + 1:02d}"
            session_id = f"{intent}_s{sess_idx + 1:02d}"
            # Realistic inter-session variability & electrode impedance shift
            session_bias = {
                "delta": float(rng.normal(0.0, 2.2)),
                "theta": float(rng.normal(0.0, 2.2)),
                "alpha": float(rng.normal(0.0, 2.5)),
                "beta": float(rng.normal(0.0, 2.5)),
                "gamma": float(rng.normal(0.0, 1.8)),
                "coherence": float(rng.normal(0.0, 0.08)),
                "asym": float(rng.normal(0.0, 0.14)),
            }
            for _ in range(windows_per_session):
                pkt = adapter.read_window(
                    duration_sec=duration_sec,
                    intent_hint=intent,
                    session_bias=session_bias,
                )
                processed, _ = preprocess_eeg_window(
                    pkt["channels"], fs=fs, notch_freq=50.0, lowcut=0.5, highcut=50.0, ma_window=3
                )
                features, _ = extract_neuralprint_features(processed, fs=fs)
                row = {
                    "session_id": session_id,
                    "subject_id": subject_id,
                    "is_simulated": True,
                    "intent": intent,
                }
                row.update(features)
                rows.append(row)

    adapter.disconnect()
    df = pd.DataFrame(rows, columns=REQUIRED_META_COLS + CANONICAL_FEATURE_NAMES)
    out_path = Path(output_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False, encoding="utf-8")
    return df


def load_dataset(csv_path: str | Path) -> tuple[pd.DataFrame, pd.Series, pd.Series, bool]:
    """Load and validate a NeuralPrint CSV dataset.

    Returns:
        (X_df, y_series, groups_series, is_simulated)
    """
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")

    df = pd.read_csv(path, encoding="utf-8")
    if "intent" not in df.columns:
        raise ValueError("Dataset must contain an 'intent' column.")

    missing_features = [c for c in CANONICAL_FEATURE_NAMES if c not in df.columns]
    if missing_features:
        raise ValueError(f"Dataset is missing required NeuralPrint features: {missing_features}")

    df["intent"] = df["intent"].map(normalize_intent_label)
    df = df[df["intent"].isin(CANONICAL_INTENTS)].copy()
    if df.empty:
        raise ValueError("Dataset contains no valid rows matching canonical intents.")

    if "session_id" in df.columns:
        groups = df["session_id"].astype(str)
    else:
        # Fall back to row index if no session ID is present
        groups = pd.Series([f"row_{i}" for i in range(len(df))], index=df.index)

    is_simulated = True
    if "is_simulated" in df.columns:
        is_simulated = bool(df["is_simulated"].astype(str).str.lower().isin(["true", "1", "yes"]).any())

    X = df[CANONICAL_FEATURE_NAMES].apply(pd.to_numeric, errors="coerce")
    # Replace infinities with NaN for SimpleImputer inside the pipeline
    X = X.replace([np.inf, -np.inf], np.nan)
    y = df["intent"].astype(str)
    return X, y, groups, is_simulated
