"""EEG signal processing, hardware honesty, and ML pipeline tests."""

from __future__ import annotations

import numpy as np
import pytest

from eeg import (
    CANONICAL_FEATURE_NAMES,
    DeviceUnavailableError,
    NeuroSkyAdapter,
    SimulatedEEGAdapter,
    assess_signal_quality,
    extract_neuralprint_features,
    preprocess_eeg_window,
)
from ml.model_manager import ModelNotLoadedError, model_manager
from ml.predict import predict_intent
from tests.conftest import register_and_login


def test_two_channel_vs_single_channel_coherence():
    adapter = SimulatedEEGAdapter(sampling_rate=256.0, seed=123)
    adapter.connect()
    pkt = adapter.read_window(duration_sec=1.0, intent_hint="thirst")
    adapter.disconnect()

    assert pkt["is_simulated"] is True
    processed_2ch, status_2ch = preprocess_eeg_window(pkt["channels"], fs=256.0, notch_freq=50.0)
    assert status_2ch["pipeline_status"] == "ok"
    feats_2ch, meta_2ch = extract_neuralprint_features(processed_2ch, fs=256.0)
    assert len(feats_2ch) == len(CANONICAL_FEATURE_NAMES) == 15
    assert meta_2ch["coherence_available"] is True
    assert feats_2ch["inter_channel_coherence"] is not None
    assert feats_2ch["hemispheric_asymmetry"] is not None

    # Single-channel must NEVER fabricate coherence or asymmetry
    single_ch = [pkt["channels"][0]]
    processed_1ch, _ = preprocess_eeg_window(single_ch, fs=256.0)
    feats_1ch, meta_1ch = extract_neuralprint_features(processed_1ch, fs=256.0)
    assert meta_1ch["coherence_available"] is False
    assert feats_1ch["inter_channel_coherence"] is None
    assert feats_1ch["hemispheric_asymmetry"] is None


def test_signal_quality_detects_flatline():
    flat = np.zeros((2, 256))
    q = assess_signal_quality(flat, fs=256.0)
    assert q["status"] == "poor"
    assert q["flatline_channels"] == 2
    assert q["quality_score"] < 0.5


def test_hardware_adapter_does_not_fake_connection():
    hw = NeuroSkyAdapter(port=None)
    with pytest.raises(DeviceUnavailableError):
        hw.connect()


def test_eeg_endpoints_and_stream(client):
    headers, _, _ = register_and_login(client, "eeg@test.com", role="patient")

    devices = client.get("/api/eeg/devices", headers=headers)
    assert devices.status_code == 200
    assert any(d["device_type"] == "simulated" for d in devices.get_json()["data"]["devices"])

    # Hardware connect without physical device should return 503 cleanly
    hw = client.post("/api/eeg/connect", headers=headers, json={"device_type": "bioamp", "port": "COM9"})
    assert hw.status_code == 503

    conn = client.post("/api/eeg/connect", headers=headers, json={"device_type": "simulated"})
    assert conn.status_code == 200
    assert conn.get_json()["data"]["is_simulated"] is True

    stream = client.post("/api/eeg/stream", headers=headers, json={"duration_sec": 1.0, "intent_hint": "yes"})
    assert stream.status_code == 200
    sdata = stream.get_json()["data"]
    assert sdata["is_simulated"] is True
    assert sdata["feature_metadata"]["coherence_available"] is True
    assert len(sdata["features"]) == 15

    latest = client.get("/api/eeg/features", headers=headers)
    assert latest.status_code == 200

    disc = client.post("/api/eeg/disconnect", headers=headers)
    assert disc.status_code == 200
    assert disc.get_json()["data"]["connected"] is False


def test_predict_missing_model_and_uncertainty(tmp_path):
    orig_dir = model_manager.models_dir
    try:
        model_manager.configure(tmp_path)  # empty dir with no model
        with pytest.raises(ModelNotLoadedError):
            predict_intent({"mean": 0.0, "std": 1.0})
    finally:
        model_manager.configure(orig_dir)

    # With demo model restored, absurdly high threshold forces uncertain result
    adapter = SimulatedEEGAdapter(sampling_rate=256.0, seed=7)
    adapter.connect()
    pkt = adapter.read_window(duration_sec=1.0, intent_hint="thirst")
    adapter.disconnect()
    proc, _ = preprocess_eeg_window(pkt["channels"], fs=256.0)
    feats, _ = extract_neuralprint_features(proc, fs=256.0)

    res = predict_intent(feats, confidence_threshold=0.999)
    assert res["is_uncertain"] is True
    assert res["predicted_intent"] == "uncertain"
    assert res["requires_confirmation"] is True
