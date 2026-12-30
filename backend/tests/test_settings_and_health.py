"""Health check, settings, and voice-cloning consent enforcement tests."""

from __future__ import annotations

from tests.conftest import register_and_login


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.get_json()["data"]
    assert data["database"]["connected"] is True
    assert data["status"] == "healthy"


def test_settings_and_voice_cloning_consent_gate(client):
    headers, _, _ = register_and_login(client, "voice@test.com", role="patient")

    # Enabling voice cloning without consent MUST be blocked (403)
    blocked = client.put("/api/settings", headers=headers, json={"voice_cloning_enabled": True})
    assert blocked.status_code == 403

    synth_blocked = client.post(
        "/api/voice/synthesize",
        headers=headers,
        json={"text": "Hello", "use_voice_cloning": True},
    )
    assert synth_blocked.status_code == 403

    # Grant explicit consent -> now permitted and falls back cleanly to standard TTS
    grant = client.put(
        "/api/settings",
        headers=headers,
        json={"voice_cloning_consent": True, "voice_cloning_enabled": True, "language": "hi"},
    )
    assert grant.status_code == 200
    assert grant.get_json()["data"]["voice_cloning_consent"] is True

    synth_ok = client.post("/api/voice/synthesize", headers=headers, json={"text": "नमस्ते"})
    assert synth_ok.status_code == 200
    sdata = synth_ok.get_json()["data"]
    assert sdata["mode"] == "standard_tts"
    assert sdata["fallback_used"] is True
    assert sdata["tts_locale"] == "hi-IN"
