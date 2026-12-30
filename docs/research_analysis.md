# NeuroVoice Research & Legacy Code Analysis

This document consolidates the findings from analyzing both uploaded archives:
- `NeuroVoice-main.zip` (containing `NeuroVoice Abstract.pdf`, identical by SHA-256 to the copy in the larger archive)
- `NeuroVoice-20261230T075029Z-1-001.zip` (12 files: Python scripts, DOCX research/patent documents, PPTX decks, PDFs)

> Originals are preserved untouched in `/home/antigravity/upload/` and extracted as a read-only backup in `/home/antigravity/NeuroVoice_original_backup/`.

## 1. Inventory of Analyzed Files

| File | Category | Key Contents & Findings |
|---|---|---|
| `NeuroVoice App.py` | Legacy Flask API | Prototype Flask server on port 5003 loading `neurovoice_model.pkl`, 3 features (`Entropy`, `Gamma_burst`, `Coherence`), 6 intents (`thirst`, `pain`, `yes`, `no`, `hunger`, `help`), multilingual dictionary (`en`, `ta`, `hi`). |
| `Alexa.py` | Unrelated script | Generic voice-assistant demo (`speech_recognition`, `pyttsx3`, `pywhatkit`, `wikipedia`, `pyjokes`). Not part of the core EEG-to-speech architecture; excluded from the rebuilt NeuroVoice runtime. |
| `Neurovoice IEEE Paper.docx` | Research paper ("NeuroVoice+") | Dual-path architecture combining (1) 8-intent communication (`thirst`, `yes`, `no`, `help`, `pain`, `emergency`, `food`, `restroom`) and (2) neuroplasticity feedback pathway (Hebbian contingent reinforcement). BioAmp EXG Pill + Arduino Nano, Ag/AgCl electrodes at FP1, FP2 (reference A0/A1). Bandpass 1–40 Hz + 50/60 Hz notch + moving average, Hjorth + bandpower + asymmetry features, Random Forest (200 trees). Specific multimodal feedback patterns (Emergency/Pain: 5 pulses / 800 Hz; Basic needs: 3 pulses / 400 Hz; Yes/No: 1 pulse / 200 Hz; threshold `c > 0.7 AND q > 0.6`, progress `+5%`). |
| `Neurovoice-Patent documentation.docx` | Patent disclosure | Non-invasive 3-electrode setup at `FP1`, `FP2`, and `A1` reference. Preprocessing via Butterworth bandpass (0.5–100 Hz). Features: coherence (synchronization between channels), entropy (signal complexity), and gamma burst power (Hilbert transform). Multi-intent classification (`Yes`, `No`, `Thirst`, `Pain`, `Emergency`) + voice output / caregiver alerts. |
| `Neurovoice.docx` | Project report | Problem statement (comparison with muscle-based ACAT), NeuralPrint time-domain features (`mean`, `std`, `power`, `entropy`), RandomForest classifier, intent-to-sentence mapping, TTS (`pyttsx3`) + optional consent-based voice cloning. |
| `NeuroVoice.pptx`, `NeuroVoice (1).pptx`, `Chart.pptx`, `Hackspora Presentation.pptx` | Presentations | Team/project identity, Flutter (Dart) + Flask REST API stack direction, multilingual Indian accessibility focus, smart caregiver alerting, references (Gasparini et al. 2022 inner speech; Haresh 2025 CSP imagined speech). |
| `NeuroVoice Abstract.pdf`, `NeuroVoice.pdf`, `Neurovoice Chart.docx` | PDFs / chart docs | High-level abstracts and visual assets matching the DOCX/PPTX specs (non-selectable image/CID streams in PDFs). |

## 2. Bugs & Gaps Identified in Legacy Code (`NeuroVoice App.py`)

1. **Broken Python dunder identifiers**: Uses `Flask(_name_)` and `if _name_ == "_main_":` (single underscores instead of `__name__` / `"__main__"`), causing immediate `NameError` at import/runtime.
2. **Missing CORS, auth, database, validation, and entry points**: No Flask-CORS, no JWT authentication, no RBAC, no database persistence, no patient/caregiver models, no calibration workflow, no EEG acquisition or preprocessing pipeline.
3. **Inconsistent feature & intent schema**:
   - `NeuroVoice App.py` used 3 features (`Entropy`, `Gamma_burst`, `Coherence`).
   - `Neurovoice.docx` used 4 features (`Mean`, `Std`, `Power`, `Entropy`).
   - `Neurovoice IEEE Paper.docx` used time-domain (mean, variance, Hjorth), frequency-domain (Theta/Alpha/Beta), and hemispheric asymmetry.
   - `NeuroVoice App.py` used `hunger` and omitted `restroom` and `emergency`; the IEEE paper standardized 8 intents (`yes`, `no`, `thirst`, `food`, `restroom`, `pain`, `help`, `emergency`).
4. **Hardcoded / missing error handling**: Missing `neurovoice_model.pkl` returned 500 with raw tracebacks; `confidence` fell back to `1.0` when `predict_proba` failed, which is unsafe for assistive communication and emergencies.
5. **No signal-processing safety**: Coherence cannot be legitimately derived from a single channel; unconfirmed/uncertain predictions had no confirmation gate.

## 3. Consolidated Technical Specification for the Rebuild

| Dimension | Unified Decision |
|---|---|
| **Intents (8 canonical)** | `yes`, `no`, `thirst`, `food`, `restroom`, `pain`, `help`, `emergency` (accepts legacy alias `hunger` -> `food`). |
| **NeuralPrint Features (15 canonical)** | Time-domain: `mean`, `std`, `variance`, `hjorth_activity`, `hjorth_mobility`, `hjorth_complexity`. Frequency-domain (Welch PSD): `delta_power`, `theta_power`, `alpha_power`, `beta_power`, `gamma_power`. Additional: `spectral_entropy`, `gamma_burst_activity` (Hilbert envelope), `inter_channel_coherence`, `hemispheric_asymmetry`. |
| **Single-channel honesty** | If `< 2` channels are provided (e.g., 1-channel NeuroSky), `inter_channel_coherence` and `hemispheric_asymmetry` are returned as `None` with `coherence_available: false` (never fabricated). |
| **Preprocessing** | Validation -> DC removal -> Artifact clipping -> 50/60 Hz Notch -> Butterworth Bandpass (0.5–50 Hz, zero-phase `sosfiltfilt`) -> Moving Average smoothing -> optional z-score normalization. |
| **Electrodes & Hardware Adapters** | Extensible adapter abstraction for `BioAmp` (FP1/FP2/A1, 2ch, 256 Hz), `NeuroSky` (FP1, 1ch, 512 Hz), `BrainLink`, `Generic`, and clearly labeled `Simulated` source (2ch, 256 Hz). |
| **Classifier** | `scikit-learn` Pipeline (`SimpleImputer` + `StandardScaler` + `RandomForestClassifier(n_estimators=200, class_weight="balanced")`) with session-grouped train/test split (`GroupShuffleSplit`) to prevent data leakage. Optional TensorFlow/Keras GRU wrapper (`gru_model.py`) loaded only if TensorFlow is installed. |
| **Multilingual Output** | Centralized UTF-8 dictionary supporting English (`en`), Tamil (`ta`), and Hindi (`hi`) for all 8 intents. |
| **Safety Gates** | Configurable confidence threshold (`0.65` default), emergency threshold (`0.80` default), explicit confirmation gate before dispatching emergency caregiver alerts. Uncertain predictions never auto-trigger emergencies. |
| **Neuroplasticity Feedback** | Implements the IEEE paper contingent feedback algorithm (`c > 0.7 AND q > 0.6`, intent-specific pulse/frequency/intensity patterns, `+5%` session progress), clearly framed as engagement/training feedback without unverified clinical claims. |
| **Voice Output** | Flutter TTS (`flutter_tts`) + optional local `pyttsx3` backend hook + consent-gated voice cloning interface (`consent_granted` mandatory, standard TTS always available as fallback). |
| **Architecture** | Modular Flask REST API (`backend/`) + SQLAlchemy (SQLite dev / MySQL prod) + JWT with token revocation + RBAC + Flutter Material 3 responsive app (`frontend/neurovoice_flutter/`). |

## 4. Scientific & Clinical Honesty Notes

- Historical slide/paper numbers (e.g., `86.7%` or `>90%` accuracy, `34.2%` signal clarity improvement) are **not** hardcoded or presented as measured performance of this codebase.
- This repository ships a **clearly labeled simulated dataset** (`dataset/sample/simulated_neuralprint_dataset.csv`) and reports only actual measured metrics in `models/evaluation_report.json` with `is_simulated_data: true` and `is_clinically_validated: false`.
- Ordinary non-invasive prefrontal EEG cannot decode arbitrary free-form thoughts; NeuroVoice implements a personalized, calibration-based multi-intent classification workflow.
