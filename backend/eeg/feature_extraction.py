"""NeuralPrint feature extraction engine.

IMPORTANT: Inter-channel coherence and hemispheric asymmetry require at least
two EEG channels (e.g., FP1 and FP2). When fewer than two channels are supplied,
those features are explicitly set to None with ``coherence_available: False``
rather than fabricating physiological values.
"""

from __future__ import annotations

import numpy as np
from scipy.signal import butter, coherence, hilbert, sosfiltfilt, welch

from eeg.preprocessing import validate_signal

CANONICAL_FEATURE_NAMES: list[str] = [
    # Time-domain
    "mean",
    "std",
    "variance",
    "hjorth_activity",
    "hjorth_mobility",
    "hjorth_complexity",
    # Frequency-domain (Welch PSD)
    "delta_power",
    "theta_power",
    "alpha_power",
    "beta_power",
    "gamma_power",
    # Additional NeuralPrint features
    "spectral_entropy",
    "gamma_burst_activity",
    "inter_channel_coherence",
    "hemispheric_asymmetry",
]

FREQ_BANDS: dict[str, tuple[float, float]] = {
    "delta_power": (0.5, 4.0),
    "theta_power": (4.0, 8.0),
    "alpha_power": (8.0, 12.0),
    "beta_power": (12.0, 30.0),
    "gamma_power": (30.0, 50.0),
}


def _hjorth_parameters(sig: np.ndarray) -> tuple[float, float, float]:
    diff1 = np.diff(sig)
    diff2 = np.diff(diff1)
    activity = float(np.var(sig))
    var_d1 = float(np.var(diff1)) if diff1.size > 0 else 0.0
    var_d2 = float(np.var(diff2)) if diff2.size > 0 else 0.0
    if activity <= 1e-12 or var_d1 <= 1e-12:
        return activity, 0.0, 0.0
    mobility = float(np.sqrt(var_d1 / activity))
    complexity = float(np.sqrt(var_d2 / var_d1) / max(mobility, 1e-12))
    return activity, mobility, complexity


def _band_power(freqs: np.ndarray, psd: np.ndarray, low: float, high: float) -> float:
    mask = (freqs >= low) & (freqs <= high)
    if not np.any(mask):
        return 0.0
    if freqs[mask].size < 2:
        return float(psd[mask][0])
    # numpy 2.x uses trapezoid; fall back gracefully on numpy 1.x trapz
    integrator = getattr(np, "trapezoid", None) or np.trapz
    return float(integrator(psd[mask], freqs[mask]))


def _spectral_entropy(psd: np.ndarray) -> float:
    positive = np.maximum(psd, 0.0)
    total = float(np.sum(positive))
    if total <= 1e-12:
        return 0.0
    prob = positive / total
    prob = prob[prob > 1e-12]
    entropy = -float(np.sum(prob * np.log2(prob)))
    max_entropy = float(np.log2(max(len(positive), 2)))
    return float(np.clip(entropy / max_entropy, 0.0, 1.0))


def _gamma_burst_activity(sig: np.ndarray, fs: float) -> float:
    """Estimate normalized gamma-band (30-50 Hz) burst activity via Hilbert envelope."""
    nyquist = 0.5 * fs
    high = min(50.0, nyquist * 0.96)
    low = 30.0
    if low >= high or sig.size <= 30:
        return 0.0
    sos = butter(4, [low / nyquist, high / nyquist], btype="bandpass", output="sos")
    gamma_sig = sosfiltfilt(sos, sig)
    envelope = np.abs(hilbert(gamma_sig))
    env_mean = float(np.mean(envelope))
    env_std = float(np.std(envelope))
    threshold = env_mean + 1.5 * env_std
    burst_ratio = float(np.mean(envelope > threshold))
    # Combine burst proportion with mean envelope magnitude (bounded sensibly)
    burst_energy = float(np.mean(envelope[envelope > threshold])) if burst_ratio > 0 else env_mean
    return float(burst_ratio * burst_energy)


def extract_neuralprint_features(
    preprocessed_channels: np.ndarray | list,
    fs: float = 256.0,
) -> tuple[dict[str, float | None], dict]:
    """Extract the 15 canonical NeuralPrint features from a preprocessed EEG window.

    Returns:
        (features_dict, metadata_dict)
    """
    arr = validate_signal(preprocessed_channels, fs=fs)
    n_channels, n_samples = arr.shape
    nperseg = min(n_samples, max(64, int(fs)))

    means, stds, variances = [], [], []
    activities, mobilities, complexities = [], [], []
    band_powers: dict[str, list[float]] = {k: [] for k in FREQ_BANDS}
    entropies, gamma_bursts = [], []

    for ch in range(n_channels):
        sig = arr[ch]
        means.append(float(np.mean(sig)))
        stds.append(float(np.std(sig)))
        variances.append(float(np.var(sig)))

        act, mob, comp = _hjorth_parameters(sig)
        activities.append(act)
        mobilities.append(mob)
        complexities.append(comp)

        freqs, psd = welch(sig, fs=fs, nperseg=nperseg)
        for band_name, (low, high) in FREQ_BANDS.items():
            band_powers[band_name].append(_band_power(freqs, psd, low, high))

        eeg_mask = (freqs >= 0.5) & (freqs <= min(50.0, 0.49 * fs))
        entropies.append(_spectral_entropy(psd[eeg_mask] if np.any(eeg_mask) else psd))
        gamma_bursts.append(_gamma_burst_activity(sig, fs=fs))

    inter_channel_coherence: float | None = None
    hemispheric_asymmetry: float | None = None
    coherence_available = False

    if n_channels >= 2:
        coherence_available = True
        c_freqs, coh = coherence(arr[0], arr[1], fs=fs, nperseg=nperseg)
        coh_mask = (c_freqs >= 4.0) & (c_freqs <= min(45.0, 0.49 * fs))
        if np.any(coh_mask):
            inter_channel_coherence = float(np.clip(np.mean(coh[coh_mask]), 0.0, 1.0))
        else:
            inter_channel_coherence = float(np.clip(np.mean(coh), 0.0, 1.0))

        # Frontal alpha asymmetry: ln(alpha_FP2) - ln(alpha_FP1)
        alpha_fp1 = max(band_powers["alpha_power"][0], 1e-12)
        alpha_fp2 = max(band_powers["alpha_power"][1], 1e-12)
        hemispheric_asymmetry = float(np.log(alpha_fp2) - np.log(alpha_fp1))

    features: dict[str, float | None] = {
        "mean": round(float(np.mean(means)), 6),
        "std": round(float(np.mean(stds)), 6),
        "variance": round(float(np.mean(variances)), 6),
        "hjorth_activity": round(float(np.mean(activities)), 6),
        "hjorth_mobility": round(float(np.mean(mobilities)), 6),
        "hjorth_complexity": round(float(np.mean(complexities)), 6),
        "delta_power": round(float(np.mean(band_powers["delta_power"])), 6),
        "theta_power": round(float(np.mean(band_powers["theta_power"])), 6),
        "alpha_power": round(float(np.mean(band_powers["alpha_power"])), 6),
        "beta_power": round(float(np.mean(band_powers["beta_power"])), 6),
        "gamma_power": round(float(np.mean(band_powers["gamma_power"])), 6),
        "spectral_entropy": round(float(np.mean(entropies)), 6),
        "gamma_burst_activity": round(float(np.mean(gamma_bursts)), 6),
        "inter_channel_coherence": (
            round(inter_channel_coherence, 6) if inter_channel_coherence is not None else None
        ),
        "hemispheric_asymmetry": (
            round(hemispheric_asymmetry, 6) if hemispheric_asymmetry is not None else None
        ),
    }

    metadata = {
        "channels_used": int(n_channels),
        "samples_per_channel": int(n_samples),
        "sampling_rate": float(fs),
        "coherence_available": coherence_available,
        "asymmetry_available": coherence_available,
        "feature_count": len(CANONICAL_FEATURE_NAMES),
        "note": (
            "Inter-channel coherence and hemispheric asymmetry require >= 2 EEG channels."
            if not coherence_available
            else "All 15 NeuralPrint features extracted."
        ),
    }
    return features, metadata


def extract_feature_vector(features: dict[str, float | None]) -> list[float]:
    """Convert a feature dictionary to an ordered list matching CANONICAL_FEATURE_NAMES.

    Missing values (such as single-channel coherence=None) are converted to NaN so the
    ML pipeline's SimpleImputer handles them cleanly without fabricating values.
    """
    vec: list[float] = []
    for name in CANONICAL_FEATURE_NAMES:
        val = features.get(name)
        if val is None:
            vec.append(float("nan"))
        else:
            vec.append(float(val))
    return vec
