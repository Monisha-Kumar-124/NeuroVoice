# EEG Hardware Integration Guide

## 1. Electrode Placement (Reference Protocol)

From the NeuroVoice patent & research documentation:
- **FP1** (Left prefrontal) — Channel 1
- **FP2** (Right prefrontal) — Channel 2
- **A1 / A0** (Mastoid / Earlobe) — Reference electrode

Use Ag/AgCl surface electrodes with conductive gel or a dry-electrode headband for non-invasive acquisition.

## 2. Supported Adapters (`backend/eeg/acquisition.py`)

| `device_type` | Hardware | Channels | Default Fs | Inter-Channel Coherence |
|---|---|---|---|---|
| `simulated` | Software waveform simulator (Dev Mode) | FP1, FP2 (2ch) | 256 Hz | Supported |
| `bioamp` | BioAmp EXG Pill + Arduino Nano | FP1, FP2 + A1 ref (2ch) | 256 Hz | Supported |
| `neurosky` | NeuroSky MindWave (ThinkGear) | FP1 (1ch) | 512 Hz | **Not supported** (`null`) |
| `brainlink` | BrainLink EEG Headband (BLE/Serial) | FP1 (1ch default) | 512 Hz | **Not supported** (`null`) |
| `generic` | Generic serial/JSON EEG stream | Configurable | 256 Hz | When `>= 2` channels |

> **Honesty invariant:** If a physical device is unavailable or `pyserial` is not installed, hardware adapters raise `DeviceUnavailableError` (HTTP `503`). NeuroVoice **never** silently substitutes simulated data when a user asks to connect real hardware.

## 3. Signal Preprocessing & Feature Consistency

Every window (training, calibration, and live inference) passes through the exact same pipeline:
1. Input validation (`64–2048 Hz`, finite values, `>= 32` samples)
2. DC offset removal
3. Spike artifact clipping (`mean ± 5 * std`)
4. Zero-phase IIR notch filter (`50 Hz` default for India/EU, configurable to `60 Hz`)
5. Zero-phase 4th-order Butterworth bandpass (`0.5–50 Hz`)
6. Moving-average smoothing (`window=3`)
7. Optional z-score normalization

## 4. Extending With Live Hardware Packets

If you stream raw samples from a custom BioAmp/Arduino serial reader or BLE bridge, POST directly to `POST /api/eeg/stream`:

```json
{
  "channels": [[...256 floats for FP1...], [...256 floats for FP2...]],
  "channel_names": ["FP1", "FP2"],
  "sampling_rate": 256.0,
  "is_simulated": false
}
```
