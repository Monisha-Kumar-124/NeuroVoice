"""Calibration workflow and prediction endpoint tests."""

from __future__ import annotations

from tests.conftest import register_and_login


def test_calibration_refuses_empty_completion_then_trains_patient_model(client, app, tmp_path):
    app.config["MODELS_DIR"] = str(tmp_path)
    from ml.model_manager import model_manager

    model_manager.configure(tmp_path)

    headers, _, _ = register_and_login(client, "cal@test.com", role="patient")
    client.post("/api/eeg/connect", headers=headers, json={"device_type": "simulated"})

    start = client.post(
        "/api/calibration/start",
        headers=headers,
        json={"target_intents": ["yes", "no", "thirst"], "samples_per_intent_target": 4},
    )
    assert start.status_code == 201
    cal_id = start.get_json()["data"]["id"]

    # Completing with 0 samples MUST fail
    premature = client.post("/api/calibration/complete", headers=headers, json={"calibration_session_id": cal_id})
    assert premature.status_code == 400

    # Collect samples across intents
    for intent in ("yes", "no", "thirst"):
        for idx in range(4):
            rec = client.post(
                "/api/calibration/sample",
                headers=headers,
                json={
                    "calibration_session_id": cal_id,
                    "intent": intent,
                    "trial_group": f"{intent}_t{idx // 2}",
                    "duration_sec": 1.0,
                },
            )
            assert rec.status_code == 201, rec.get_json()

    done = client.post("/api/calibration/complete", headers=headers, json={"calibration_session_id": cal_id})
    assert done.status_code == 200, done.get_json()
    d = done.get_json()["data"]
    assert d["model"]["is_clinically_validated"] is False
    assert d["session"]["status"] == "completed"

    # Now predict using the freshly calibrated patient model
    pred = client.post("/api/predict", headers=headers, json={"intent_hint": "yes", "lang": "ta"})
    assert pred.status_code == 200, pred.get_json()
    pdata = pred.get_json()["data"]
    assert pdata["is_personalized_model"] is True
    assert pdata["language"] == "ta"

    hist = client.get("/api/predict/history", headers=headers)
    assert hist.status_code == 200
    assert hist.get_json()["data"]["count"] >= 1


def test_predict_returns_503_when_no_model_exists(client, app, tmp_path):
    from ml.model_manager import model_manager

    orig_dir = model_manager.models_dir
    try:
        model_manager.configure(tmp_path)
        headers, _, _ = register_and_login(client, "nomodel@test.com", role="patient")
        client.post("/api/eeg/connect", headers=headers, json={"device_type": "simulated"})
        resp = client.post("/api/predict", headers=headers, json={"intent_hint": "yes"})
        assert resp.status_code == 503
    finally:
        model_manager.configure(orig_dir)
