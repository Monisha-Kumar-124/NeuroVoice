"""Thread-safe ML model loader and cache supporting patient-specific and demo models."""

from __future__ import annotations

import json
import logging
import threading
from pathlib import Path

import joblib

from ml.feature_engineering import CANONICAL_FEATURE_NAMES

DEMO_MODEL_FILENAME = "demo_rf_model.joblib"
EVAL_REPORT_FILENAME = "evaluation_report.json"


class ModelNotLoadedError(RuntimeError):
    """Raised when no trained model artifact is available on disk."""


class ModelManager:
    """Loads and caches patient-specific models with graceful fallback to the demo model."""

    def __init__(self, models_dir: str | Path | None = None) -> None:
        self._lock = threading.Lock()
        self._models_dir: Path | None = Path(models_dir).resolve() if models_dir else None
        self._cache: dict[str, dict] = {}

    def configure(self, models_dir: str | Path) -> None:
        with self._lock:
            self._models_dir = Path(models_dir).resolve()
            self._cache.clear()

    @property
    def models_dir(self) -> Path:
        if self._models_dir is None:
            self._models_dir = Path(__file__).resolve().parents[2] / "models"
        return self._models_dir

    def _load_bundle(self, path: Path) -> dict | None:
        if not path.exists():
            return None
        key = str(path.resolve())
        mtime = path.stat().st_mtime
        with self._lock:
            cached = self._cache.get(key)
            if cached and cached.get("_mtime") == mtime:
                return cached
        try:
            bundle = joblib.load(path)
        except Exception as exc:
            logging.getLogger("neurovoice.ml").warning(
                "Failed to load model '%s': %s", path.name, exc
            )
            return None
        if not isinstance(bundle, dict) or "pipeline" not in bundle:
            # Support raw sklearn estimator fallback if ever placed manually
            bundle = {
                "pipeline": bundle,
                "feature_names": CANONICAL_FEATURE_NAMES,
                "classes": [str(c) for c in getattr(bundle, "classes_", [])],
                "is_simulated_data": True,
                "is_clinically_validated": False,
                "model_name": path.name,
            }
        bundle["_mtime"] = mtime
        bundle["_path"] = str(path.resolve())
        with self._lock:
            self._cache[key] = bundle
        return bundle

    def get_active_model(self, patient_id: int | None = None) -> dict | None:
        if patient_id is not None:
            patient_path = self.models_dir / f"patient_{patient_id}_rf_model.joblib"
            bundle = self._load_bundle(patient_path)
            if bundle is not None:
                return bundle
        demo_path = self.models_dir / DEMO_MODEL_FILENAME
        return self._load_bundle(demo_path)

    def invalidate_patient_model(self, patient_id: int) -> None:
        patient_path = str((self.models_dir / f"patient_{patient_id}_rf_model.joblib").resolve())
        with self._lock:
            self._cache.pop(patient_path, None)

    def get_demo_evaluation_report(self) -> dict | None:
        report_path = self.models_dir / EVAL_REPORT_FILENAME
        if not report_path.exists():
            return None
        try:
            with report_path.open("r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return None

    def status(self, patient_id: int | None = None) -> dict:
        bundle = self.get_active_model(patient_id=patient_id)
        if bundle is None:
            return {
                "loaded": False,
                "model_name": None,
                "is_personalized": False,
                "is_simulated_data": True,
                "is_clinically_validated": False,
            }
        return {
            "loaded": True,
            "model_name": bundle.get("model_name"),
            "algorithm": bundle.get("algorithm", "RandomForest"),
            "classes": bundle.get("classes", []),
            "feature_count": len(bundle.get("feature_names", [])),
            "is_personalized": bool(bundle.get("patient_id") is not None),
            "is_simulated_data": bool(bundle.get("is_simulated_data", True)),
            "is_clinically_validated": bool(bundle.get("is_clinically_validated", False)),
            "metrics": bundle.get("metrics"),
        }


model_manager = ModelManager()
