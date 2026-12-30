"""Honest model evaluation reporting (no hardcoded accuracy claims)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)


def evaluate_classifier(
    model,
    X_test,
    y_test,
    labels: list[str],
    is_simulated_data: bool = True,
    split_strategy: str = "GroupShuffleSplit(session_id)",
    extra_notes: str | None = None,
) -> dict:
    """Compute real measured evaluation metrics on a held-out test set."""
    y_pred = model.predict(X_test)
    acc = float(accuracy_score(y_test, y_pred))
    macro_p, macro_r, macro_f1, _ = precision_recall_fscore_support(
        y_test, y_pred, labels=labels, average="macro", zero_division=0
    )
    per_p, per_r, per_f1, per_sup = precision_recall_fscore_support(
        y_test, y_pred, labels=labels, average=None, zero_division=0
    )
    cm = confusion_matrix(y_test, y_pred, labels=labels)

    per_class = {}
    for idx, label in enumerate(labels):
        per_class[label] = {
            "precision": round(float(per_p[idx]), 4),
            "recall": round(float(per_r[idx]), 4),
            "f1_score": round(float(per_f1[idx]), 4),
            "support": int(per_sup[idx]),
        }

    report = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "split_strategy": split_strategy,
        "test_samples": int(len(y_test)),
        "classes": list(labels),
        "accuracy": round(acc, 4),
        "macro_precision": round(float(macro_p), 4),
        "macro_recall": round(float(macro_r), 4),
        "macro_f1": round(float(macro_f1), 4),
        "per_class": per_class,
        "confusion_matrix": {
            "labels": list(labels),
            "matrix": np.asarray(cm, dtype=int).tolist(),
        },
        "is_simulated_data": bool(is_simulated_data),
        "is_clinically_validated": False,
        "disclaimer": (
            "DEMONSTRATION MODEL trained on clearly labeled simulated EEG data. "
            "Metrics reflect held-out simulated sessions only and are NOT clinically validated."
            if is_simulated_data
            else "Patient-calibrated model evaluated on collected session data. "
            "Not clinically validated for medical diagnosis."
        ),
    }
    if extra_notes:
        report["notes"] = extra_notes
    return report


def save_evaluation_report(report: dict, output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    return path
