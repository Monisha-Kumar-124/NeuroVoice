"""NeuroVoice EEG signal-processing engine package."""

from eeg.acquisition import (
    ADAPTER_REGISTRY,
    BaseEEGAdapter,
    BioAmpAdapter,
    BrainLinkAdapter,
    DeviceUnavailableError,
    GenericEEGAdapter,
    NeuroSkyAdapter,
    SimulatedEEGAdapter,
    list_supported_devices,
)
from eeg.device_manager import EEGDeviceManager, device_manager
from eeg.feature_extraction import (
    CANONICAL_FEATURE_NAMES,
    extract_feature_vector,
    extract_neuralprint_features,
)
from eeg.filtering import bandpass_filter, moving_average_filter, notch_filter
from eeg.preprocessing import preprocess_eeg_window, validate_signal
from eeg.signal_quality import assess_signal_quality

__all__ = [
    "CANONICAL_FEATURE_NAMES",
    "ADAPTER_REGISTRY",
    "BaseEEGAdapter",
    "SimulatedEEGAdapter",
    "NeuroSkyAdapter",
    "BrainLinkAdapter",
    "BioAmpAdapter",
    "GenericEEGAdapter",
    "DeviceUnavailableError",
    "EEGDeviceManager",
    "device_manager",
    "list_supported_devices",
    "moving_average_filter",
    "bandpass_filter",
    "notch_filter",
    "validate_signal",
    "preprocess_eeg_window",
    "assess_signal_quality",
    "extract_neuralprint_features",
    "extract_feature_vector",
]
