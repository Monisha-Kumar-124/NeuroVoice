# NeuroVoice Sample Dataset

> **IMPORTANT DISCLAIMER:** `dataset/sample/simulated_neuralprint_dataset.csv` is **synthetically generated** using `backend/eeg/acquisition.py` (`SimulatedEEGAdapter`) and processed through `preprocess_eeg_window` + `extract_neuralprint_features`.
>
> **It is NOT real patient EEG data and CANNOT be used for clinical validation.**

## File

- `sample/simulated_neuralprint_dataset.csv` — 960 windows across 96 simulated sessions (`12 sessions × 8 intents × 10 windows/session`).

## Schema

| Column | Type | Description |
|---|---|---|
| `session_id` | string | Unique session identifier used for leak-free `GroupShuffleSplit` |
| `subject_id` | string | Simulated subject group (`SIM_SUBJ_01`–`SIM_SUBJ_04`) |
| `is_simulated` | bool | Always `True` for synthetic rows |
| `intent` | string | One of `yes`, `no`, `thirst`, `food`, `restroom`, `pain`, `help`, `emergency` |
| `mean`, `std`, `variance` | float | Time-domain statistics (µV) |
| `hjorth_activity`, `hjorth_mobility`, `hjorth_complexity` | float | Hjorth parameters |
| `delta_power`, `theta_power`, `alpha_power`, `beta_power`, `gamma_power` | float | Welch PSD bandpowers |
| `spectral_entropy` | float | Normalized Shannon spectral entropy `[0, 1]` |
| `gamma_burst_activity` | float | Hilbert-envelope gamma (30–50 Hz) burst metric |
| `inter_channel_coherence` | float | Mean coherence between FP1 and FP2 (4–45 Hz) |
| `hemispheric_asymmetry` | float | `ln(alpha_FP2) - ln(alpha_FP1)` |

## Regenerating & Retraining

```bash
cd backend
python -m ml.train_model --regenerate
```

This writes the dataset, retrains `models/demo_rf_model.joblib`, and updates `models/evaluation_report.json` using real held-out session evaluation.
