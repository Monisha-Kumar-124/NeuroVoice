# NeuroVoice

**"Giving Thoughts a Voice."**

*NeuroVoice: A Brainprint-Based Thought-to-Speech and Voice Cloning Communication System for Mute and Paralyzed Patients.*

## Live Preview

- **Web App (Flutter Web + Flask API):** https://neurovoice-hjin55ulna-el.a.run.app
- **API Health Check:** https://neurovoice-hjin55ulna-el.a.run.app/api/health
- **Accessibility-First Flow (No Patient Password Typing):**
  - Sign in as **Caregiver** (`caregiver@neurovoice.demo` / `DemoCaregiver@123`), then tap **Bedside Mode** on the patient card *(or generate a 6-digit **Pair Code** and enter it via **Pair Patient Bedside Device** on the Welcome screen)*.
- **Demo Setup Accounts (Simulated EEG Mode):**
  - **Caregiver:** `caregiver@neurovoice.demo` / `DemoCaregiver@123`
  - **Patient (manual setup/calibration):** `patient@neurovoice.demo` / `DemoPatient@123`

> Hosted on the free Google Cloud Run Starter Tier (`asia-south1`). Because there is no physical EEG headset attached in the browser preview, EEG streams run in clearly labeled **Simulated Mode** and demo data resets on cold starts.

NeuroVoice is an end-to-end, AI-powered assistive communication platform designed for individuals with speech impairments, paralysis, or locked-in syndrome, alongside a role-protected dashboard for caregivers and healthcare professionals.

> **Scientific & Clinical Honesty Notice:** Ordinary non-invasive prefrontal EEG cannot decode arbitrary free-form thoughts. NeuroVoice implements a personalized, calibration-based **8-intent classification workflow** with confidence gating and explicit emergency confirmation. Simulated EEG waveforms and the bundled demonstration model (`is_simulated_data: true`, `is_clinically_validated: false`) are **not** clinically validated medical devices.

---

## Key Features

- **EEG Signal-Processing Engine (`backend/eeg/`):**
  - Validation, DC offset removal, spike artifact clipping, 50/60 Hz zero-phase IIR notch filter, 0.5–50 Hz Butterworth bandpass (`sosfiltfilt`), moving-average smoothing.
  - Signal quality assessment (flatline, clipping, line-noise ratio, SNR estimate).
  - **15 Canonical NeuralPrint Features:** Mean, Std, Variance, Hjorth (Activity, Mobility, Complexity), Welch PSD Bandpowers (Delta, Theta, Alpha, Beta, Gamma), Spectral Entropy, Hilbert-envelope Gamma Burst Activity, Inter-Channel Coherence, and Frontal Alpha Hemispheric Asymmetry.
  - Honest single-channel behavior: coherence and asymmetry return `null` (`coherence_available: false`) when fewer than 2 channels are provided.
  - Extensible device adapters: `Simulated` (2ch FP1/FP2 dev mode), `BioAmp EXG Pill`, `NeuroSky MindWave`, `BrainLink`, and `Generic`.
- **Machine Learning Pipeline (`backend/ml/`):**
  - Leak-free session-grouped train/test evaluation (`GroupShuffleSplit` by `session_id`).
  - `RandomForestClassifier(n_estimators=200, class_weight="balanced")` inside a `SimpleImputer` + `StandardScaler` pipeline.
  - Patient-specific calibration & model persistence (`models/patient_<id>_rf_model.joblib`).
  - Optional guarded TensorFlow/Keras GRU wrapper (`backend/ml/gru_model.py`).
  - Confidence threshold gating with `uncertain` output and mandatory confirmation before emergency alerts.
- **Multilingual Voice Output (`backend/communication/` & Flutter TTS):**
  - Centralized UTF-8 translations for **English (`en`)**, **Tamil (`ta`)**, and **Hindi (`hi`)** across all 8 intents: `YES`, `NO`, `THIRST`, `FOOD`, `RESTROOM`, `PAIN`, `HELP`, `EMERGENCY` (legacy `hunger` alias mapped to `food`).
  - Flutter TTS voice selection, speed, pitch, volume, and live preview.
  - Consent-gated optional voice cloning interface (standard TTS fallback always enabled).
- **Neuroplasticity Feedback Module:**
  - Implements the NeuroVoice+ research paper's contingent feedback algorithm (`confidence > 0.7 AND signal_quality > 0.6`, intent-specific pulse/frequency/intensity patterns, `+5%` training progress).
- **Caregiver Dashboard & RBAC Security:**
  - JWT authentication with `Werkzeug` password hashing and server-side token revocation (`/api/auth/logout`).
  - Strict role-based access control: caregivers can only view history/alerts for linked patients.
  - Real-time alert acknowledgment workflow triggered **only** by confirmed communications.
- **Responsive Flutter App (`frontend/neurovoice_flutter/`):**
  - Material 3 dark healthcare-tech palette (Deep Navy, Electric Blue, Cyan, Soft White) across Android, Windows, Linux, and Web.
  - Configurable backend URL for Android emulator (`10.0.2.2:5000`), physical Android phone (LAN IP), and desktop/web (`127.0.0.1:5000`).

---

## Architecture

```mermaid
flowchart LR
    A["EEG Headset (FP1, FP2, A1)<br/>or Simulator"] --> B["Acquisition &<br/>Preprocessing"]
    B --> C["NeuralPrint Features<br/>(15 Features)"]
    C --> D["Random Forest<br/>Classifier"]
    D --> E["Confidence &<br/>Confirmation Gate"]
    E --> F["Multilingual Sentence<br/>Engine (EN / TA / HI)"]
    F --> G["TTS / Consent-Gated<br/>Voice Output"]
    F --> H["Patient UI &<br/>Neuroplasticity Feedback"]
    E -->|Confirmed Alerts| I["Caregiver Dashboard<br/>& Notifications"]
```

See [docs/architecture.md](docs/architecture.md) for the full architecture and database ER diagram.

---

## Measured Demo Model Evaluation (Simulated Data)

Generated strictly from `dataset/sample/simulated_neuralprint_dataset.csv` (960 windows, 96 independent simulated sessions) evaluated with `GroupShuffleSplit(session_id, test_size=0.25)` (`240` held-out test windows):

| Metric | Measured Value |
|---|---|
| Accuracy | **0.6833** (68.33%) |
| Macro Precision | **0.7000** |
| Macro Recall | **0.7292** |
| Macro F1-Score | **0.6852** |
| Data Source | **Simulated (`is_simulated_data: true`)** |
| Clinical Validation | **No (`is_clinically_validated: false`)** |

Full per-class metrics and confusion matrix are stored in [models/evaluation_report.json](models/evaluation_report.json).

---

## Technology Stack

- **Frontend:** Flutter, Dart, Material 3, Provider, `http`, `shared_preferences`, `flutter_tts`, `intl`
- **Backend:** Python 3.12, Flask, Flask-CORS, Flask-SQLAlchemy, Flask-JWT-Extended, SQLAlchemy 2.0, `python-dotenv`
- **ML & DSP:** NumPy, Pandas, SciPy, Scikit-learn, Joblib (optional TensorFlow/Keras GRU)
- **Database:** SQLite (development), MySQL via `PyMySQL` (production)
- **Testing:** `pytest` (backend), `flutter analyze` & `flutter test` (frontend)

---

## Quick Start (Windows)

```powershell
# Backend
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python app.py

# Frontend (second terminal)
cd frontend\neurovoice_flutter
flutter pub get
flutter run
```

Or run the cross-platform helper scripts:
```bash
python scripts/setup.py
python scripts/run_dev.py
```

Seeded dev accounts (when running with `--seed-demo` or `SEED_DEMO_ACCOUNTS=1`):
- **Patient:** `patient@neurovoice.demo` / `DemoPatient@123`
- **Caregiver:** `caregiver@neurovoice.demo` / `DemoCaregiver@123`

Full instructions for Windows, Linux, Android Emulator, physical Android devices, and MySQL are in [docs/setup.md](docs/setup.md).

---

## Running Tests

```bash
# Backend pytest suite
cd backend
.venv/bin/pytest -v        # Windows: .venv\Scripts\pytest -v

# Flutter static analysis & tests
cd frontend/neurovoice_flutter
flutter analyze
flutter test
```

---

## Documentation

- [docs/research_analysis.md](docs/research_analysis.md) — Analysis of original research papers, patent disclosure, and legacy code bugs fixed
- [docs/architecture.md](docs/architecture.md) — Modular architecture and ER diagram
- [docs/setup.md](docs/setup.md) — Installation & connectivity guide (Windows/Linux/Android/MySQL)
- [docs/api_documentation.md](docs/api_documentation.md) — Complete REST API reference
- [docs/eeg_integration.md](docs/eeg_integration.md) — Electrode placement & hardware adapter guide
- [docs/user_guide.md](docs/user_guide.md) — Patient & caregiver workflows
- [dataset/README.md](dataset/README.md) — Simulated sample dataset documentation

---

## Screenshots

*(Add screenshots of the Splash, Patient Dashboard, EEG Monitoring, Brain Calibration, Thought-to-Speech, and Caregiver Dashboard screens here after running on your target device.)*

## Limitations & Future Enhancements

- Current demo metrics come from synthetic prefrontal waveforms; clinical validation requires IRB-approved studies with real patient EEG recordings.
- Physical EEG headset adapters (`BioAmp`, `NeuroSky`, `BrainLink`) require real serial/BLE hardware and `pyserial` (`backend/requirements-optional.txt`).
- Future enhancements: real-time WebSocket streaming, live BLE integration directly in Flutter, additional Indian regional languages, context-aware intent ranking, and multi-session longitudinal evaluation.

## License

Released under the [MIT License](LICENSE).
