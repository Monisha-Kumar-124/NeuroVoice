"""Communication, multilingual, neuroplasticity, and caregiver safety gate tests."""

from __future__ import annotations

from communication.neuroplasticity import evaluate_feedback
from tests.conftest import register_and_login


def test_multilingual_translations_and_legacy_alias(client):
    headers, _, _ = register_and_login(client, "multi@test.com", role="patient")

    en = client.post("/api/communication/generate", headers=headers, json={"intent": "thirst", "lang": "en", "confirmed": True})
    assert en.status_code == 201
    assert en.get_json()["data"]["sentence"] == "I am thirsty. Please give me some water."

    ta = client.post("/api/communication/generate", headers=headers, json={"intent": "hunger", "lang": "ta", "confirmed": True})
    assert ta.status_code == 201
    assert ta.get_json()["data"]["communication"]["intent"] == "food"
    assert "உணவு" in ta.get_json()["data"]["sentence"]

    hi = client.post("/api/communication/generate", headers=headers, json={"intent": "emergency", "lang": "hi", "confirmed": False})
    assert hi.status_code == 201
    assert "आपात" in hi.get_json()["data"]["sentence"]
    # Unconfirmed emergency stays pending
    assert hi.get_json()["data"]["communication"]["status"] == "pending_confirmation"


def test_emergency_confirmation_gate_and_caregiver_rbac(client):
    p_headers, _, p_prof = register_and_login(client, "pat1@test.com", role="patient", name="Patient One")
    c_headers, _, _ = register_and_login(client, "cg1@test.com", role="caregiver", name="Caregiver One")
    other_cg_headers, _, _ = register_and_login(client, "cg2@test.com", role="caregiver", name="Other Caregiver")

    # Link Caregiver One to Patient One
    link = client.post("/api/patient/caregivers/link", headers=p_headers, json={"caregiver_email": "cg1@test.com"})
    assert link.status_code == 201

    # Unlinked caregiver MUST NOT view Patient One's history
    denied = client.get(f"/api/caregiver/patients/{p_prof['id']}/history", headers=other_cg_headers)
    assert denied.status_code == 403

    # Unconfirmed emergency MUST NOT fire caregiver alert
    em = client.post(
        "/api/communication/generate",
        headers=p_headers,
        json={"intent": "emergency", "lang": "en", "confirmed": False, "is_simulated": True},
    )
    assert em.status_code == 201
    em_data = em.get_json()["data"]
    assert em_data["caregiver_alerts_sent"] == 0
    comm_id = em_data["communication"]["id"]

    notifs_before = client.get("/api/caregiver/notifications", headers=c_headers)
    assert notifs_before.get_json()["data"]["unread_count"] == 0

    # Confirm emergency -> MUST alert linked caregiver
    conf = client.post(f"/api/communication/{comm_id}/confirm", headers=p_headers, json={"action": "confirm"})
    assert conf.status_code == 200
    assert conf.get_json()["data"]["caregiver_alerts_sent"] == 1

    notifs_after = client.get("/api/caregiver/notifications", headers=c_headers)
    ndata = notifs_after.get_json()["data"]
    assert ndata["unread_count"] == 1
    notif_id = ndata["notifications"][0]["id"]
    assert ndata["notifications"][0]["severity"] == "critical"

    # Acknowledge notification
    ack = client.put(f"/api/caregiver/notifications/{notif_id}/acknowledge", headers=c_headers)
    assert ack.status_code == 200
    assert ack.get_json()["data"]["status"] == "acknowledged"


def test_neuroplasticity_feedback_algorithm():
    low = evaluate_feedback("emergency", confidence=0.6, signal_quality=0.8, current_progress=10.0)
    assert low["triggered"] is False
    assert low["progress_after"] == 10.0

    high = evaluate_feedback(
        "emergency",
        confidence=0.85,
        signal_quality=0.9,
        current_progress=10.0,
        visual_enabled=True,
        audio_enabled=True,
        vibration_enabled=True,
    )
    assert high["triggered"] is True
    assert high["vibration_pulses"] == 5
    assert high["tone_frequency_hz"] == 800
    assert high["progress_after"] == 15.0
