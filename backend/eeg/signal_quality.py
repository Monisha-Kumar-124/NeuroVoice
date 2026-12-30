"""EEG signal quality assessment utilities."""

from __future__ import annotations

import numpy as np
from scipy.signal import welch

from eeg.preprocessing import validate_signal


def assess_signal_quality(
    raw_channels: np.ndarray | list,
    fs: float = 256.0,
    notch_freq: float = 50.0,
) -> dict:
    """Evaluate electrode contact, flatline, clipping, line noise, and SNR proxy.

    Returns a score in [0.0, 1.0] and status ("good" | "fair" | "poor").
    """
    arr = validate_signal(raw_channels, fs=fs)
    n_channels, n_samples = arr.shape

    stds = np.std(arr, axis=-1)
    ptp_uv = np.ptp(arr, axis=-1)
    mean_amplitude_uv = float(np.mean(ptp_uv))

    # Flatline detection (poor contact / disconnected electrode)
    flatline_channels = int(np.sum(stds < 1e-3))
    flatline_ratio = flatline_channels / float(n_channels)

    # Clipping/saturation detection (common ADC ceiling >= 250 uV peak)
    clipped_ratio = float(np.mean(np.abs(arr) >= 250.0))

    # Line-noise ratio vs. physiological EEG band (1-40 Hz)
    nperseg = min(n_samples, max(64, int(fs)))
    line_ratios = []
    snr_values = []
    for ch in range(n_channels):
        centered = arr[ch] - np.mean(arr[ch])
        freqs, psd = welch(centered, fs=fs, nperseg=nperseg)
        eeg_mask = (freqs >= 1.0) & (freqs <= 40.0)
        line_mask = np.abs(freqs - notch_freq) <= 2.0
        noise_mask = freqs > 45.0

        eeg_power = float(np.sum(psd[eeg_mask])) if np.any(eeg_mask) else 0.0
        line_power = float(np.sum(psd[line_mask])) if np.any(line_mask) else 0.0
        hf_noise_power = float(np.sum(psd[noise_mask])) if np.any(noise_mask) else 1e-9

        total_ref = eeg_power + line_power + 1e-12
        line_ratios.append(line_power / total_ref)
        snr_values.append(eeg_power / max(hf_noise_power, 1e-9))

    line_noise_ratio = float(np.mean(line_ratios))
    snr_proxy = float(np.mean(snr_values))
    snr_db = float(10.0 * np.log10(max(snr_proxy, 1e-6)))

    # Composite score in [0, 1]
    score = 1.0
    score -= 0.65 * flatline_ratio
    score -= min(0.45, clipped_ratio * 2.5)
    score -= min(0.35, max(0.0, line_noise_ratio - 0.10) * 1.2)
    if snr_db < 3.0:
        score -= min(0.30, (3.0 - snr_db) * 0.05)

    score = float(np.clip(score, 0.0, 1.0))
    if score >= 0.72 and flatline_channels == 0:
        status = "good"
    elif score >= 0.45:
        status = "fair"
    else:
        status = "poor"

    return {
        "quality_score": round(score, 4),
        "status": status,
        "amplitude_uv": round(mean_amplitude_uv, 2),
        "flatline_channels": flatline_channels,
        "clipped_ratio": round(clipped_ratio, 4),
        "line_noise_ratio": round(line_noise_ratio, 4),
        "snr_db_estimate": round(snr_db, 2),
    }
