# NeuroVoice REST API Documentation

Base URL: `http://127.0.0.1:5000/api`  
Content-Type: `application/json; charset=utf-8`  
Auth Header (protected routes): `Authorization: Bearer <access_token>`

## Standard Response Envelope

**Success (`2xx`):**
```json
{ "success": true, "message": "OK", "data": { ... } }
```

**Error (`4xx` / `5xx`):**
```json
{ "success": false, "error": "Human-readable error message", "details": ... }
```

## 1. Health

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/health` | Public | DB status, active model status, version, server time |

## 2. Authentication

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/auth/register` | Public | Register `patient` or `caregiver` (`email`, `full_name`, `password`, `role`, `preferred_language`) |
| `POST` | `/api/auth/login` | Public | Authenticate and receive JWT `access_token` |
| `POST` | `/api/auth/logout` | JWT | Revoke current JWT token in `revoked_tokens` |
| `GET` | `/api/auth/me` | JWT | Return current user and role profile |
| `POST` | `/api/auth/pair-bedside` | Public | Pair a patient's bedside device once using a 6-digit caregiver code (`bedside_mode: true`, 30-day patient JWT) |
| `POST` | `/api/auth/verify-bedside-pin` | Patient | Verify the hashed caregiver exit PIN before unlocking settings or unpairing Bedside Mode |

## 3. Patient

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/patient/profile` | Patient | Profile, linked caregivers, EEG & model status |
| `PUT` | `/api/patient/profile` | Patient | Update name, phone, notes, language, electrode config |
| `GET` | `/api/patient/dashboard` | Patient | Dashboard summary, EEG status, recent communications |
| `POST` | `/api/patient/caregivers/link` | Patient | Link a caregiver account by `caregiver_email` |

## 4. EEG Processing

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/eeg/devices` | Patient/Caregiver | List supported adapters (`simulated`, `bioamp`, `neurosky`, `brainlink`, `generic`) |
| `POST` | `/api/eeg/connect` | Patient | Connect device (`device_type`, optional `port`, `sampling_rate`). Absent hardware returns `503` |
| `POST` | `/api/eeg/disconnect` | Patient | Disconnect active EEG device and close session |
| `GET` | `/api/eeg/status` | Patient | Current connection status, channel list, signal quality |
| `POST` | `/api/eeg/stream` | Patient | Acquire (or accept `channels`) window, preprocess, assess quality, extract 15 NeuralPrint features |
| `GET` | `/api/eeg/features` | Patient | Retrieve latest cached NeuralPrint features |

## 5. Brain Calibration

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/calibration/start` | Patient | Start session (`target_intents`, `samples_per_intent_target`) |
| `POST` | `/api/calibration/sample` | Patient | Capture/submit valid EEG sample for `intent` |
| `POST` | `/api/calibration/complete` | Patient | Train & save personalized RF model (refuses `0` samples or `< 2` intents) |
| `GET` | `/api/calibration/status` | Patient | Current session counts, active model, demo evaluation report |

## 6. Prediction & Communication

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/predict` | Patient | Classify NeuralPrint features (`features`, `channels`, legacy fields, or connected device). Returns `503` if no model loaded; gates `uncertain` & `emergency` |
| `GET` | `/api/predict/history` | Patient | Recent ML predictions |
| `GET` | `/api/communication/translations` | Public | Complete UTF-8 dictionary for `en`, `ta`, `hi` |
| `POST` | `/api/communication/generate` | Patient | Generate localized sentence for manual/assistive intent (`intent`, `lang`, `confirmed`) |
| `POST` | `/api/communication/<id>/confirm` | Patient | Confirm or cancel pending/uncertain communication; dispatches caregiver alerts on confirmation |
| `GET` | `/api/communication/history` | Patient | Searchable/filterable communication history (`search`, `intent`, `status`, `date_from`, `date_to`) |
| `POST` | `/api/voice/synthesize` | Patient/Caregiver | TTS synthesis metadata / optional `pyttsx3`; rejects cloning without explicit consent (`403`) |
| `GET` | `/api/neuroplasticity/progress` | Patient | Session feedback metrics and training progress |

## 7. Caregiver (RBAC-Protected)

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/caregiver/patients` | Caregiver | Connected patients with EEG status and latest communication |
| `POST` | `/api/caregiver/patients/link` | Caregiver | Link patient by `patient_email` |
| `GET` | `/api/caregiver/patients/<id>/history` | Caregiver | History for a **linked** patient (`403` otherwise) |
| `GET` | `/api/caregiver/notifications` | Caregiver | Alerts (`?status=unread\|acknowledged`) |
| `PUT` | `/api/caregiver/notifications/<id>/acknowledge` | Caregiver | Acknowledge notification |
| `POST` | `/api/caregiver/patients/<id>/pairing-code` | Caregiver | Generate a single-use 6-digit pairing code (15 min expiry) and set hashed caregiver exit PIN |
| `POST` | `/api/caregiver/patients/<id>/launch-bedside` | Caregiver | Switch the current device directly into hands-free Bedside Mode for a linked patient |

## 8. Settings

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/settings` | JWT | Retrieve language, thresholds, TTS, feedback, and caregiver notification preferences |
| `PUT` | `/api/settings` | JWT | Update settings; rejects `voice_cloning_enabled: true` without consent (`403`) |
