# NeuroVoice Architecture

## 1. End-to-End System Flow

```mermaid
flowchart TD
    EEG["EEG Headset (FP1, FP2, A1)<br/>or Simulated EEG Source"] --> ACQ["EEG Acquisition Adapters<br/>(BioAmp / NeuroSky / BrainLink / Simulated)"]
    ACQ --> PRE["Signal Preprocessing<br/>DC removal · Artifact clip · 50/60 Hz Notch · Bandpass 0.5–50 Hz · MA"]
    PRE --> QUAL["Signal Quality Assessment<br/>(flatline, clipping, line noise, SNR)"]
    PRE --> FEAT["NeuralPrint Feature Extraction (15 features)<br/>Time · Hjorth · Welch PSD · Entropy · Gamma Burst · Coherence*"]
    FEAT --> ML["ML Classification<br/>Random Forest Pipeline (Demo or Patient-Calibrated)<br/>+ Optional GRU Module"]
    ML --> GATE["Confidence & Safety Gate<br/>(Uncertain / Emergency Confirmation)"]
    GATE --> ENGINE["Intent-to-Sentence Engine<br/>(English · Tamil · Hindi)"]
    ENGINE --> TTS["Voice Output<br/>Flutter TTS / Optional pyttsx3<br/>Consent-Gated Voice Cloning Interface"]
    ENGINE --> NP["Neuroplasticity Feedback Module<br/>(c > 0.7 AND q > 0.6 contingent patterns)"]
    GATE --> DB[("SQLAlchemy DB<br/>SQLite Dev / MySQL Prod")]
    DB --> PAT["Patient Flutter App (Material 3)"]
    GATE -->|Confirmed Alerts Only| CG["Caregiver Notification Service & Dashboard"]
```

`*` Inter-channel coherence and hemispheric asymmetry are computed **only** when `>= 2` channels are available; single-channel devices return `null` (`coherence_available: false`).

## 2. Database Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o| patient_profiles : has
    users ||--o| caregiver_profiles : has
    users ||--o| user_settings : has
    caregiver_profiles ||--o{ caregiver_patient_links : links
    patient_profiles ||--o{ caregiver_patient_links : linked_to
    patient_profiles ||--o{ eeg_sessions : records
    eeg_sessions ||--o{ eeg_samples : contains
    patient_profiles ||--o{ calibration_sessions : calibrates
    calibration_sessions ||--o{ calibration_samples : collects
    patient_profiles ||--o{ communication_history : generates
    communication_history ||--o{ emergency_notifications : triggers
    caregiver_profiles ||--o{ emergency_notifications : receives
    patient_profiles ||--o{ model_metadata : owns_optional
```

## 3. Modular Directory Layout

- `backend/eeg/` — Device adapters, filtering, preprocessing, signal quality, 15-feature extraction, device manager.
- `backend/ml/` — Feature schema, simulated dataset generator, leak-free session-grouped trainer, evaluator, model cache, inference safety gate, optional TensorFlow GRU wrapper.
- `backend/communication/` — Multilingual UTF-8 translations (`en`, `ta`, `hi`), priority ranking, voice synthesis (TTS + consent gate), neuroplasticity feedback algorithm.
- `backend/notifications/` — Caregiver alert dispatcher strictly gated on confirmed communications.
- `backend/models/` — SQLAlchemy ORM models including JWT revocation (`revoked_tokens`).
- `backend/routes/` — Versioned REST blueprints under `/api/*`.
- `frontend/neurovoice_flutter/` — Responsive Flutter Material 3 application with `Provider` state management.
