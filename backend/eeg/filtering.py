"""Digital signal-processing filters for EEG signals."""

from __future__ import annotations

import numpy as np
from scipy.signal import butter, filtfilt, iirnotch, sosfiltfilt


def moving_average_filter(signal: np.ndarray, window_size: int = 5) -> np.ndarray:
    """Apply a centered moving-average smoothing filter along the last axis."""
    arr = np.asarray(signal, dtype=np.float64)
    if window_size <= 1 or arr.shape[-1] < window_size:
        return arr.copy()
    kernel = np.ones(window_size, dtype=np.float64) / float(window_size)
    if arr.ndim == 1:
        return np.convolve(arr, kernel, mode="same")
    return np.apply_along_axis(lambda row: np.convolve(row, kernel, mode="same"), -1, arr)


def bandpass_filter(
    signal: np.ndarray,
    lowcut: float = 0.5,
    highcut: float = 50.0,
    fs: float = 256.0,
    order: int = 4,
) -> np.ndarray:
    """Zero-phase Butterworth bandpass filter using second-order sections."""
    arr = np.asarray(signal, dtype=np.float64)
    nyquist = 0.5 * fs
    low = max(0.1, float(lowcut)) / nyquist
    high = min(float(highcut), nyquist * 0.98) / nyquist
    if low >= high:
        raise ValueError(
            f"Invalid bandpass cutoff frequencies ({lowcut}, {highcut}) for fs={fs} Hz."
        )
    if arr.shape[-1] <= 3 * (order * 2 + 1):
        # Signal too short for filtfilt padding; return unaltered copy
        return arr.copy()
    sos = butter(order, [low, high], btype="bandpass", output="sos")
    return sosfiltfilt(sos, arr, axis=-1)


def notch_filter(
    signal: np.ndarray,
    notch_freq: float = 50.0,
    fs: float = 256.0,
    quality_factor: float = 30.0,
) -> np.ndarray:
    """Zero-phase IIR notch filter to suppress 50 Hz or 60 Hz power-line interference."""
    arr = np.asarray(signal, dtype=np.float64)
    nyquist = 0.5 * fs
    if notch_freq <= 0 or notch_freq >= nyquist * 0.98:
        return arr.copy()
    if arr.shape[-1] <= 18:
        return arr.copy()
    b, a = iirnotch(w0=notch_freq, Q=quality_factor, fs=fs)
    return filtfilt(b, a, arr, axis=-1)
