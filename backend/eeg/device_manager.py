"""Per-patient EEG device lifecycle, caching, and reconnection manager."""

from __future__ import annotations

import threading
from datetime import datetime, timezone

from eeg.acquisition import (
    ADAPTER_REGISTRY,
    BaseEEGAdapter,
    DeviceUnavailableError,
    list_supported_devices,
)


class EEGDeviceManager:
    """Thread-safe manager tracking connected EEG adapters per patient."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._adapters: dict[int, BaseEEGAdapter] = {}
        self._session_ids: dict[int, int] = {}
        self._last_features: dict[int, dict] = {}
        self._last_quality: dict[int, dict] = {}
        self._last_updated: dict[int, str] = {}

    @staticmethod
    def available_devices() -> list[dict]:
        return list_supported_devices()

    def connect(
        self,
        patient_id: int,
        device_type: str = "simulated",
        sampling_rate: float | None = None,
        port: str | None = None,
    ) -> dict:
        key = (device_type or "simulated").strip().lower()
        adapter_cls = ADAPTER_REGISTRY.get(key)
        if adapter_cls is None:
            raise ValueError(
                f"Unknown device_type '{device_type}'. "
                f"Supported: {', '.join(ADAPTER_REGISTRY.keys())}."
            )
        adapter = adapter_cls(sampling_rate=sampling_rate, port=port)
        info = adapter.connect()  # May raise DeviceUnavailableError for absent hardware
        with self._lock:
            old = self._adapters.get(patient_id)
            if old is not None:
                try:
                    old.disconnect()
                except Exception:
                    pass
            self._adapters[patient_id] = adapter
            self._last_updated[patient_id] = datetime.now(timezone.utc).isoformat()
        return info

    def set_session_id(self, patient_id: int, session_id: int | None) -> None:
        with self._lock:
            if session_id is None:
                self._session_ids.pop(patient_id, None)
            else:
                self._session_ids[patient_id] = session_id

    def get_session_id(self, patient_id: int) -> int | None:
        with self._lock:
            return self._session_ids.get(patient_id)

    def disconnect(self, patient_id: int) -> None:
        with self._lock:
            adapter = self._adapters.pop(patient_id, None)
            self._session_ids.pop(patient_id, None)
            if adapter is not None:
                adapter.disconnect()

    def get_adapter(self, patient_id: int) -> BaseEEGAdapter | None:
        with self._lock:
            return self._adapters.get(patient_id)

    def acquire_window(
        self,
        patient_id: int,
        duration_sec: float = 1.0,
        intent_hint: str | None = None,
    ) -> dict:
        adapter = self.get_adapter(patient_id)
        if adapter is None or not adapter.is_connected:
            raise DeviceUnavailableError(
                "No EEG device is connected for this patient. Call /api/eeg/connect first."
            )
        return adapter.read_window(duration_sec=duration_sec, intent_hint=intent_hint)

    def update_latest(
        self,
        patient_id: int,
        features: dict,
        feature_meta: dict,
        quality: dict,
    ) -> None:
        with self._lock:
            self._last_features[patient_id] = {
                "features": features,
                "metadata": feature_meta,
            }
            self._last_quality[patient_id] = quality
            self._last_updated[patient_id] = datetime.now(timezone.utc).isoformat()

    def get_latest_features(self, patient_id: int) -> dict | None:
        with self._lock:
            cached = self._last_features.get(patient_id)
            if cached is None:
                return None
            return {
                **cached,
                "signal_quality": self._last_quality.get(patient_id),
                "updated_at": self._last_updated.get(patient_id),
            }

    def get_status(self, patient_id: int) -> dict:
        with self._lock:
            adapter = self._adapters.get(patient_id)
            if adapter is None:
                return {
                    "connected": False,
                    "device_type": None,
                    "display_name": None,
                    "is_simulated": False,
                    "channels": [],
                    "sampling_rate": None,
                    "session_id": None,
                    "signal_quality": None,
                    "updated_at": self._last_updated.get(patient_id),
                }
            info = adapter.get_info()
            info["session_id"] = self._session_ids.get(patient_id)
            info["signal_quality"] = self._last_quality.get(patient_id)
            info["updated_at"] = self._last_updated.get(patient_id)
            return info


device_manager = EEGDeviceManager()
