"""EEG hardware adapter abstractions and clearly labeled simulated EEG source."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone

import numpy as np


class DeviceUnavailableError(RuntimeError):
    """Raised when a physical EEG hardware device is not connected or accessible."""


# Spectral simulation profiles for development/demo testing only.
# These synthetic profiles DO NOT represent real clinical EEG decoding.
SIMULATED_INTENT_PROFILES: dict[str, dict[str, float]] = {
    "yes": {
        "delta": 6.0, "theta": 5.0, "alpha": 16.0, "beta": 8.0, "gamma": 3.0,
        "coherence": 0.72, "asym": 0.25, "burst_amp": 2.0,
    },
    "no": {
        "delta": 6.5, "theta": 7.5, "alpha": 8.5, "beta": 14.0, "gamma": 4.0,
        "coherence": 0.45, "asym": -0.35, "burst_amp": 3.5,
    },
    "thirst": {
        "delta": 10.0, "theta": 13.0, "alpha": 9.0, "beta": 7.0, "gamma": 3.5,
        "coherence": 0.58, "asym": 0.10, "burst_amp": 3.0,
    },
    "food": {
        "delta": 12.5, "theta": 11.0, "alpha": 10.5, "beta": 6.5, "gamma": 2.8,
        "coherence": 0.62, "asym": -0.05, "burst_amp": 2.2,
    },
    "restroom": {
        "delta": 8.0, "theta": 15.0, "alpha": 7.0, "beta": 11.0, "gamma": 5.0,
        "coherence": 0.38, "asym": 0.30, "burst_amp": 5.0,
    },
    "pain": {
        "delta": 7.0, "theta": 8.0, "alpha": 5.0, "beta": 16.0, "gamma": 11.5,
        "coherence": 0.30, "asym": -0.50, "burst_amp": 12.0,
    },
    "help": {
        "delta": 5.5, "theta": 11.5, "alpha": 6.0, "beta": 18.0, "gamma": 7.5,
        "coherence": 0.50, "asym": 0.48, "burst_amp": 7.5,
    },
    "emergency": {
        "delta": 5.0, "theta": 9.0, "alpha": 4.0, "beta": 22.0, "gamma": 16.5,
        "coherence": 0.85, "asym": -0.60, "burst_amp": 19.0,
    },
}


class BaseEEGAdapter(ABC):
    """Abstract base interface for all EEG hardware adapters and simulators."""

    device_type: str = "base"
    display_name: str = "Base EEG Device"
    is_simulated: bool = False
    default_channels: tuple[str, ...] = ("FP1", "FP2")
    default_sampling_rate: float = 256.0
    supported_sampling_rates: tuple[float, ...] = (128.0, 256.0, 512.0)

    def __init__(self, sampling_rate: float | None = None, port: str | None = None):
        self.sampling_rate = float(sampling_rate or self.default_sampling_rate)
        self.port = port
        self._connected = False
        self.validate_sampling_rate(self.sampling_rate)

    def validate_sampling_rate(self, fs: float) -> None:
        if not (64.0 <= float(fs) <= 2048.0):
            raise ValueError(f"Unsupported sampling rate: {fs} Hz (expected 64–2048 Hz).")

    @property
    def is_connected(self) -> bool:
        return self._connected

    @abstractmethod
    def connect(self) -> dict:
        """Open connection to the device or raise DeviceUnavailableError."""

    @abstractmethod
    def disconnect(self) -> None:
        """Close connection cleanly."""

    @abstractmethod
    def read_window(
        self, duration_sec: float = 1.0, intent_hint: str | None = None
    ) -> dict:
        """Acquire a window of EEG samples across configured channels."""

    def get_info(self) -> dict:
        return {
            "device_type": self.device_type,
            "display_name": self.display_name,
            "channels": list(self.default_channels),
            "channel_count": len(self.default_channels),
            "sampling_rate": self.sampling_rate,
            "is_simulated": self.is_simulated,
            "connected": self._connected,
            "port": self.port,
        }


class SimulatedEEGAdapter(BaseEEGAdapter):
    """Synthetic dual-channel (FP1, FP2) EEG waveform generator for development and testing.

    All emitted packets explicitly carry ``is_simulated: True``.
    """

    device_type = "simulated"
    display_name = "Simulated EEG (FP1/FP2 Dev Mode)"
    is_simulated = True
    default_channels = ("FP1", "FP2")
    default_sampling_rate = 256.0

    def __init__(
        self,
        sampling_rate: float | None = 256.0,
        port: str | None = None,
        seed: int | None = None,
    ):
        super().__init__(sampling_rate=sampling_rate, port=port)
        self._rng = np.random.default_rng(seed)
        self._phase_offset = 0.0

    def connect(self) -> dict:
        self._connected = True
        return self.get_info()

    def disconnect(self) -> None:
        self._connected = False

    def read_window(
        self,
        duration_sec: float = 1.0,
        intent_hint: str | None = None,
        session_bias: dict[str, float] | None = None,
    ) -> dict:
        if not self._connected:
            raise DeviceUnavailableError("Simulated EEG adapter is not connected.")

        duration = float(np.clip(duration_sec, 0.25, 10.0))
        n_samples = int(round(duration * self.sampling_rate))
        t = np.arange(n_samples, dtype=np.float64) / self.sampling_rate + self._phase_offset
        self._phase_offset += duration

        intent_key = (intent_hint or "").strip().lower()
        if intent_key == "hunger":
            intent_key = "food"
        if intent_key in SIMULATED_INTENT_PROFILES:
            prof = SIMULATED_INTENT_PROFILES[intent_key]
        else:
            intent_key = "neutral"
            prof = {
                "delta": 7.5, "theta": 8.0, "alpha": 11.0, "beta": 9.0, "gamma": 4.0,
                "coherence": 0.55, "asym": 0.0, "burst_amp": 3.0,
            }

        bias = session_bias or {}

        def _jitter(val: float, scale: float = 0.16) -> float:
            return max(0.2, float(val * (1.0 + self._rng.normal(0.0, scale))))

        # Shared carrier waves control inter-channel coherence realistically
        d_freq = self._rng.uniform(1.0, 3.5)
        th_freq = self._rng.uniform(4.5, 7.5)
        al_freq = self._rng.uniform(8.5, 11.5)
        bt_freq = self._rng.uniform(14.0, 26.0)
        gm_freq = self._rng.uniform(32.0, 44.0)

        coh_target = float(np.clip(prof["coherence"] + bias.get("coherence", 0.0) + self._rng.normal(0, 0.07), 0.1, 0.96))
        asym = float(prof["asym"] + bias.get("asym", 0.0) + self._rng.normal(0, 0.12))
        alpha_fp1_scale = float(np.exp(-asym * 0.5))
        alpha_fp2_scale = float(np.exp(asym * 0.5))

        def _build_channel(alpha_scale: float, phase_shift: float) -> np.ndarray:
            return (
                _jitter(prof["delta"] + bias.get("delta", 0.0)) * np.sin(2 * np.pi * d_freq * t + phase_shift)
                + _jitter(prof["theta"] + bias.get("theta", 0.0)) * np.sin(2 * np.pi * th_freq * t + phase_shift * 0.8)
                + _jitter(prof["alpha"] + bias.get("alpha", 0.0)) * alpha_scale * np.sin(2 * np.pi * al_freq * t + phase_shift)
                + _jitter(prof["beta"] + bias.get("beta", 0.0)) * np.sin(2 * np.pi * bt_freq * t + phase_shift * 1.1)
                + _jitter(prof["gamma"] + bias.get("gamma", 0.0)) * np.sin(2 * np.pi * gm_freq * t + phase_shift * 0.5)
            )

        shared = _build_channel(1.0, float(self._rng.uniform(0, 2 * np.pi)))
        indep_fp1 = _build_channel(alpha_fp1_scale, float(self._rng.uniform(0, 2 * np.pi)))
        indep_fp2 = _build_channel(alpha_fp2_scale, float(self._rng.uniform(0, 2 * np.pi)))

        mix = float(np.sqrt(coh_target))
        comp = float(np.sqrt(max(0.0, 1.0 - coh_target)))
        fp1 = (mix * shared * alpha_fp1_scale + comp * indep_fp1)
        fp2 = (mix * shared * alpha_fp2_scale + comp * indep_fp2)

        # Transient gamma burst localized inside window
        burst_amp = max(0.0, prof["burst_amp"] + self._rng.normal(0.0, prof["burst_amp"] * 0.25))
        if burst_amp > 0.5:
            center = self._rng.uniform(0.2, 0.8) * duration + t[0]
            width = self._rng.uniform(0.04, 0.12)
            envelope = np.exp(-0.5 * ((t - center) / width) ** 2)
            burst_wave = burst_amp * envelope * np.sin(2 * np.pi * self._rng.uniform(34.0, 46.0) * t)
            fp1 = fp1 + burst_wave
            fp2 = fp2 + burst_wave * self._rng.uniform(0.75, 1.1)

        # Add gentle sensor noise + subtle 50 Hz line noise for filtering pipeline to clean
        line_noise = 1.5 * np.sin(2 * np.pi * 50.0 * t)
        fp1 = fp1 + line_noise + self._rng.normal(0.0, 3.2, size=n_samples)
        fp2 = fp2 + line_noise * 0.9 + self._rng.normal(0.0, 3.2, size=n_samples)

        return {
            "channels": [fp1.tolist(), fp2.tolist()],
            "channel_names": list(self.default_channels),
            "sampling_rate": self.sampling_rate,
            "is_simulated": True,
            "device_type": self.device_type,
            "intent_hint": intent_key,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


class _SerialHardwareAdapter(BaseEEGAdapter):
    """Base for physical serial/BLE EEG adapters that require real hardware."""

    def connect(self) -> dict:
        if not self.port:
            raise DeviceUnavailableError(
                f"{self.display_name} requires a valid serial/BLE port (e.g., COM3 or /dev/ttyUSB0)."
            )
        try:
            import serial  # type: ignore  # noqa: F401
        except ImportError as exc:
            raise DeviceUnavailableError(
                f"pyserial is not installed. Install optional dependencies from "
                f"backend/requirements-optional.txt to connect {self.display_name}."
            ) from exc
        raise DeviceUnavailableError(
            f"Physical {self.display_name} hardware is not detected on port '{self.port}'. "
            f"Switch to 'simulated' mode for development without hardware."
        )

    def disconnect(self) -> None:
        self._connected = False

    def read_window(
        self, duration_sec: float = 1.0, intent_hint: str | None = None
    ) -> dict:
        raise DeviceUnavailableError(
            f"{self.display_name} is not connected to live hardware."
        )


class NeuroSkyAdapter(_SerialHardwareAdapter):
    """NeuroSky MindWave adapter (single-channel FP1, 512 Hz ThinkGear framing)."""

    device_type = "neurosky"
    display_name = "NeuroSky MindWave (1ch FP1)"
    is_simulated = False
    default_channels = ("FP1",)
    default_sampling_rate = 512.0


class BrainLinkAdapter(_SerialHardwareAdapter):
    """BrainLink headband adapter (1–2 channel BLE/Serial)."""

    device_type = "brainlink"
    display_name = "BrainLink EEG Headband"
    is_simulated = False
    default_channels = ("FP1",)
    default_sampling_rate = 512.0


class BioAmpAdapter(_SerialHardwareAdapter):
    """BioAmp EXG Pill / Arduino Nano adapter (FP1, FP2 with A1 reference, 256 Hz)."""

    device_type = "bioamp"
    display_name = "BioAmp EXG Pill (FP1/FP2 + A1)"
    is_simulated = False
    default_channels = ("FP1", "FP2")
    default_sampling_rate = 256.0


class GenericEEGAdapter(_SerialHardwareAdapter):
    """Generic multi-channel EEG stream adapter."""

    device_type = "generic"
    display_name = "Generic EEG Stream"
    is_simulated = False
    default_channels = ("FP1", "FP2")
    default_sampling_rate = 256.0


ADAPTER_REGISTRY: dict[str, type[BaseEEGAdapter]] = {
    "simulated": SimulatedEEGAdapter,
    "bioamp": BioAmpAdapter,
    "neurosky": NeuroSkyAdapter,
    "brainlink": BrainLinkAdapter,
    "generic": GenericEEGAdapter,
}


def list_supported_devices() -> list[dict]:
    """Return metadata for all supported EEG device adapters."""
    devices = []
    for key, cls in ADAPTER_REGISTRY.items():
        devices.append(
            {
                "device_type": key,
                "display_name": cls.display_name,
                "channels": list(cls.default_channels),
                "channel_count": len(cls.default_channels),
                "default_sampling_rate": cls.default_sampling_rate,
                "is_simulated": cls.is_simulated,
                "supports_coherence": len(cls.default_channels) >= 2,
            }
        )
    return devices
