"""Training routines for the demo Random Forest model and patient-specific calibration models."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import (
    GroupShuffleSplit,
    StratifiedKFold,
    cross_val_score,
    train_test_split,
)

from eeg.feature_extraction import CANONICAL_FEATURE_NAMES
from ml.dataset_loader import generate_simulated_dataset, load_dataset
from ml.evaluate_model import evaluate_classifier, save_evaluation_report
from ml.feature_engineering import (
    CANONICAL_INTENTS,
    build_feature_dataframe,
    create_rf_pipeline,
    normalize_intent_label,
)
from ml.model_manager import DEMO_MODEL_FILENAME, EVAL_REPORT_FILENAME


def train_and_save_demo_model(
    dataset_csv: str | Path | None = None,
    model_out: str | Path | None = None,
    report_out: str | Path | None = None,
    regenerate_dataset: bool = False,
) -> tuple[dict, dict]:
    """Train the shared demonstration Random Forest model using session-grouped splits."""
    repo_root = Path(__file__).resolve().parents[2]
    csv_path = Path(dataset_csv) if dataset_csv else repo_root / "dataset" / "sample" / "simulated_neuralprint_dataset.csv"
    model_path = Path(model_out) if model_out else repo_root / "models" / DEMO_MODEL_FILENAME
    report_path = Path(report_out) if report_out else repo_root / "models" / EVAL_REPORT_FILENAME

    if regenerate_dataset or not csv_path.exists():
        generate_simulated_dataset(csv_path)

    X, y, groups, is_simulated = load_dataset(csv_path)

    # Session-grouped split avoids data leakage across windows from the same session
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    train_idx, test_idx = next(splitter.split(X, y, groups=groups))
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

    pipeline = create_rf_pipeline(n_estimators=200, random_state=42)
    pipeline.fit(X_train, y_train)

    labels = [c for c in CANONICAL_INTENTS if c in set(y.unique())]
    report = evaluate_classifier(
        pipeline,
        X_test,
        y_test,
        labels=labels,
        is_simulated_data=is_simulated,
        split_strategy="GroupShuffleSplit(session_id, test_size=0.25)",
        extra_notes=(
            f"Total dataset rows: {len(X)}; train rows: {len(X_train)}; test rows: {len(X_test)}; "
            f"unique sessions: {groups.nunique()}."
        ),
    )

    bundle = {
        "pipeline": pipeline,
        "model_name": DEMO_MODEL_FILENAME,
        "algorithm": "RandomForestClassifier(n_estimators=200)",
        "patient_id": None,
        "feature_names": CANONICAL_FEATURE_NAMES,
        "classes": [str(c) for c in pipeline.named_steps["clf"].classes_],
        "is_simulated_data": is_simulated,
        "is_clinically_validated": False,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "metrics": {
            "accuracy": report["accuracy"],
            "macro_precision": report["macro_precision"],
            "macro_recall": report["macro_recall"],
            "macro_f1": report["macro_f1"],
            "test_samples": report["test_samples"],
        },
    }

    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, model_path)
    save_evaluation_report(report, report_path)
    return bundle, report


def train_personalized_model(
    calibration_samples: list[dict],
    patient_id: int,
    models_dir: str | Path,
) -> tuple[Path, dict]:
    """Train and persist a patient-specific Random Forest model from calibration samples."""
    if not calibration_samples:
        raise ValueError("Cannot train a personalized model with zero calibration samples.")

    labels_raw = [normalize_intent_label(s.get("intent", "")) for s in calibration_samples]
    feature_dicts = [s.get("features") or {} for s in calibration_samples]
    groups_raw = [str(s.get("trial_group") or f"g_{i}") for i, s in enumerate(calibration_samples)]
    is_simulated = any(bool(s.get("is_simulated", True)) for s in calibration_samples)

    X = build_feature_dataframe(feature_dicts)
    y = pd.Series(labels_raw)
    groups = pd.Series(groups_raw)

    unique_classes = sorted(y.unique().tolist())
    if len(unique_classes) < 2:
        raise ValueError(
            "Calibration requires valid EEG samples for at least 2 different intents."
        )
    if len(y) < 6:
        raise ValueError(
            f"Calibration requires at least 6 total samples across intents (got {len(y)})."
        )

    counts = y.value_counts()
    min_class_count = int(counts.min())
    split_strategy = "train_full_with_cv"
    metrics_report: dict

    if groups.nunique() >= 4 and len(y) >= 12:
        splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
        train_idx, test_idx = next(splitter.split(X, y, groups=groups))
        if len(set(y.iloc[train_idx])) >= 2 and len(test_idx) >= 2:
            eval_pipe = create_rf_pipeline(n_estimators=150, random_state=42)
            eval_pipe.fit(X.iloc[train_idx], y.iloc[train_idx])
            metrics_report = evaluate_classifier(
                eval_pipe,
                X.iloc[test_idx],
                y.iloc[test_idx],
                labels=unique_classes,
                is_simulated_data=is_simulated,
                split_strategy="GroupShuffleSplit(trial_group, test_size=0.25)",
            )
            split_strategy = metrics_report["split_strategy"]
        else:
            metrics_report = _fallback_eval(X, y, unique_classes, min_class_count, is_simulated)
    elif min_class_count >= 2 and len(y) >= 2 * len(unique_classes):
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, stratify=y, random_state=42
        )
        eval_pipe = create_rf_pipeline(n_estimators=150, random_state=42)
        eval_pipe.fit(X_train, y_train)
        metrics_report = evaluate_classifier(
            eval_pipe,
            X_test,
            y_test,
            labels=unique_classes,
            is_simulated_data=is_simulated,
            split_strategy="StratifiedTrainTestSplit(test_size=0.25)",
        )
        split_strategy = metrics_report["split_strategy"]
    else:
        metrics_report = _fallback_eval(X, y, unique_classes, min_class_count, is_simulated)

    # Fit final deployed personalized model on all validated calibration samples
    final_pipe = create_rf_pipeline(n_estimators=200, random_state=42)
    final_pipe.fit(X, y)

    model_filename = f"patient_{patient_id}_rf_model.joblib"
    out_path = Path(models_dir).resolve() / model_filename
    out_path.parent.mkdir(parents=True, exist_ok=True)

    bundle = {
        "pipeline": final_pipe,
        "model_name": model_filename,
        "algorithm": "RandomForestClassifier(n_estimators=200)",
        "patient_id": int(patient_id),
        "feature_names": CANONICAL_FEATURE_NAMES,
        "classes": [str(c) for c in final_pipe.named_steps["clf"].classes_],
        "is_simulated_data": is_simulated,
        "is_clinically_validated": False,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "total_samples": int(len(y)),
        "split_strategy": split_strategy,
        "metrics": {
            "accuracy": metrics_report["accuracy"],
            "macro_precision": metrics_report["macro_precision"],
            "macro_recall": metrics_report["macro_recall"],
            "macro_f1": metrics_report["macro_f1"],
            "test_samples": metrics_report["test_samples"],
        },
    }
    joblib.dump(bundle, out_path)
    return out_path, metrics_report


def _fallback_eval(X, y, unique_classes: list[str], min_class_count: int, is_simulated: bool) -> dict:
    if min_class_count >= 2:
        n_splits = min(3, min_class_count)
        cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
        scores = cross_val_score(create_rf_pipeline(n_estimators=100, random_state=42), X, y, cv=cv)
        acc = float(np.mean(scores))
        strategy = f"StratifiedKFold(n_splits={n_splits})"
    else:
        acc = 0.0
        strategy = "insufficient_samples_per_class_for_cv"
    return {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "split_strategy": strategy,
        "test_samples": int(len(y)),
        "classes": unique_classes,
        "accuracy": round(acc, 4),
        "macro_precision": round(acc, 4),
        "macro_recall": round(acc, 4),
        "macro_f1": round(acc, 4),
        "per_class": {},
        "confusion_matrix": {"labels": unique_classes, "matrix": []},
        "is_simulated_data": is_simulated,
        "is_clinically_validated": False,
        "disclaimer": (
            "Limited calibration samples available; collect more trials per intent "
            "across multiple sessions for reliable held-out evaluation."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train the NeuroVoice demonstration Random Forest model.")
    parser.add_argument("--regenerate", action="store_true", help="Regenerate simulated sample dataset.")
    parser.add_argument("--dataset", type=str, default=None, help="Path to CSV dataset.")
    parser.add_argument("--model-out", type=str, default=None, help="Output joblib path.")
    parser.add_argument("--report-out", type=str, default=None, help="Output evaluation JSON path.")
    args = parser.parse_args()

    bundle, report = train_and_save_demo_model(
        dataset_csv=args.dataset,
        model_out=args.model_out,
        report_out=args.report_out,
        regenerate_dataset=args.regenerate,
    )
    print(f"Saved model: {bundle['model_name']} ({len(bundle['classes'])} classes)")
    print(f"Split: {report['split_strategy']}")
    print(
        f"Measured metrics (SIMULATED DATA, NOT clinically validated): "
        f"accuracy={report['accuracy']:.4f}, "
        f"macro_precision={report['macro_precision']:.4f}, "
        f"macro_recall={report['macro_recall']:.4f}, "
        f"macro_f1={report['macro_f1']:.4f}"
    )
