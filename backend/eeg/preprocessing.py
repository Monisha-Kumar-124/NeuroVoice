"""EEG signal validation, artifact handling, normalization, and preprocessing pipeline."""

from __future__ import annotations

import numpy as np

from eeg.filtering import bandpass_filter, moving_average_filter, notch_filter

MIN_SAMPLING_RATE = 64.0
MAX_SAMPLING_RATE = 2048.0
MIN_SAMPLES = 32


def validate_signal(channels: np.ndarray | list, fs: float = 256.0) -> np.ndarray:
    """Validate and coerce EEG input into a 2D float64 array of shape (n_channels, n_samples)."""
    if not (MIN_SAMPLING_RATE <= float(fs) <= MAX_SAMPLING_RATE):
        raise ValueError(
            f"Sampling rate {fs} Hz is outside supported range "
            f"[{MIN_SAMPLING_RATE}, {MAX_SAMPLING_RATE}] Hz."
        )
    arr = np.asarray(channels, dtype=np.float64)
    if arr.ndim == 1:
        arr = arr[np.newaxis, :]
    if arr.ndim != 2:
        raise ValueError("EEG signal must be a 1D or 2D array (channels x samples).")
    if arr.shape[0] < 1:
        raise ValueError("EEG signal must contain at least one channel.")
    if arr.shape[1] < MIN_SAMPLES:
        raise ValueError(
            f"EEG window must contain at least {MIN_SAMPLES} samples (got {arr.shape[1]})."
        )
    if not np.all(np.isfinite(arr)):
        raise ValueError("EEG signal contains NaN or infinite values.")
    return arr


def remove_dc_offset(signal: np.ndarray) -> np.ndarray:
    """Subtract per-channel mean to remove DC drift."""
    arr = np.asarray(signal, dtype=np.float64)
    return arr - np.mean(arr, axis=-1, keepdims=True)


def clip_artifacts(signal: np.ndarray, z_threshold: float = 5.0) -> tuple[np.ndarray, int]:
    """Clip extreme spike artifacts beyond mean +/- z_threshold * std per channel."""
    arr = np.asarray(signal, dtype=np.float64).copy()
    clipped_count = 0
    for ch in range(arr.shape[0]):
        mean = np.mean(arr[ch])
        std = np.std(arr[ch])
        if std > 1e-12:
            low = mean - z_threshold * std
            high = mean + z_threshold * std
            mask = (arr[ch] < low) | (arr[ch] > high)
            clipped_count += int(np.sum(mask))
            arr[ch] = np.clip(arr[ch], low, high)
    return arr, clipped_count


def normalize_signal(signal: np.ndarray) -> np.ndarray:
    """Per-channel z-score normalization with zero-variance protection."""
    arr = np.asarray(signal, dtype=np.float64)
    means = np.mean(arr, axis=-1, keepdims=True)
    stds = np.std(arr, axis=-1, keepdims=True)
    safe_stds = np.where(stds > 1e-12, stds, 1.0)
    return (arr - means) / safe_stds


def preprocess_eeg_window(
    channels: np.ndarray | list,
    fs: float = 256.0,
    notch_freq: float = 50.0,
    lowcut: float = 0.5,
    highcut: float = 50.0,
    ma_window: int = 3,
    normalize: bool = False,
) -> tuple[np.ndarray, dict]:
    """Run the standard NeuroVoice preprocessing pipeline.

    Keep preprocessing consistent between offline training and live inference.
    Note: normalization is optional so raw microvolt scale is preserved when
    computing bandpower/amplitude features unless explicitly requested.
    """
    arr = validate_signal(channels, fs=fs)
    dc_removed = remove_dc_offset(arr)
    de_spiked, clipped_samples = clip_artifacts(dc_removed, z_threshold=5.0)
    notched = notch_filter(de_spiked, notch_freq=notch_freq, fs=fs)
    bandpassed = bandpass_filter(notched, lowcut=lowcut, highcut=highcut, fs=fs)
    smoothed = moving_average_filter(bandpassed, window_size=ma_window)
    output = normalize_signal(smoothed) if normalize else smoothed

    status = {
        "channels": int(output.shape[0]),
        "samples": int(output.shape[1]),
        "sampling_rate": float(fs),
        "notch_freq_hz": float(notch_freq),
        "bandpass_hz": [float(lowcut), float(min(highcut, 0.49 * fs))],
        "moving_average_window": int(ma_window),
        "artifacts_clipped": clipped_samples,
        "normalized": bool(normalize),
        "pipeline_status": "ok",
    }
    return output, status
