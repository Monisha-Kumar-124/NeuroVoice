# NeuroVoice User Guide

## Caregiver-Paired Hands-Free Bedside Mode (Recommended for Paralyzed Patients)

Paralyzed or locked-in patients should **never** have to type credentials or touch the screen to log in:

1. **Caregiver Generates Pairing Code:** Sign in on the caregiver's phone/PC → open **Caregiver Dashboard** → tap **Pair Code** on the patient's card → set a 4–8 digit **Caregiver Exit PIN** → get a single-use **6-digit code** (valid for 15 minutes).
   - *(On a shared tablet, tap **Bedside Mode** directly on the patient's card to switch immediately.)*
2. **One-Time Device Pairing:** On the patient's bedside device, tap **Pair Patient Bedside Device** and enter the 6-digit code once.
3. **Hands-Free Operation:** From then on, the app **skips Welcome/Login entirely** and boots straight into full-screen **Hands-Free Bedside Mode**, automatically connecting EEG (Simulated fallback in demo mode) and continuously scanning intents while keeping emergencies confirmation-gated.
4. **Caregiver Unlock:** Tap the **lock icon** in the top-right corner and enter the **Caregiver Exit PIN** to access full patient controls or unpair the device.

## Patient Workflow (Setup / Calibration / Testing)

1. **Sign In / Register:** Choose **Patient Login** or create a patient account with your preferred language (`English`, `தமிழ்`, or `हिन्दी`).
2. **Connect EEG Source:** Open the **EEG** tab. Select `Simulated EEG` for development without hardware, or select your hardware adapter with its serial/BLE port.
3. **Monitor Signal Quality:** Tap **Start Monitoring** to inspect live waveforms, amplitude (µV), signal quality score, spectral entropy, gamma burst activity, and coherence (`N/A (1ch)` for single-channel headsets).
4. **Brain Calibration (Recommended):** Open **Calibrate**, pick at least 2 target intents, start a session, record multiple samples per intent, and tap **Train Personalized Model** to build your patient-specific classifier.
5. **Communicate (Thought-to-Speech):** Open **Speak**, adjust the confidence threshold if desired, and tap **Capture & Predict from EEG** (or tap any large intent card directly).
   - Uncertain predictions and **EMERGENCY** intents require explicit confirmation before dispatching alerts.
   - Confirmed messages are spoken aloud using your configured TTS language, voice, speed, pitch, and volume.
6. **Voice & Consent Settings:** Configure TTS parameters, neuroplasticity feedback toggles (visual/audio/vibration), and optional personalized voice cloning (strictly gated behind explicit informed consent, with standard TTS fallback).
7. **Link a Caregiver:** Open **Profile** and enter your caregiver’s registered email to connect them.

## Caregiver Workflow

1. **Sign In / Register:** Choose **Caregiver Login** and sign in with a caregiver account.
2. **Link Patient:** Tap the **+** (Link Patient) icon and enter the patient’s email address (or ask the patient to link you).
3. **Monitor Alerts:** Confirmed high-priority (`PAIN`, `HELP`) and `CRITICAL` (`EMERGENCY`) messages appear in **Emergency & Patient Alerts**. Tap **Acknowledge** once addressed.
4. **View History:** Tap any connected patient card to review their communication history (access is strictly restricted to linked caregivers).
