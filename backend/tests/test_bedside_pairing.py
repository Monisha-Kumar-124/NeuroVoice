"""Tests for caregiver-paired hands-free bedside mode and exit PIN verification."""

from __future__ import annotations

from tests.conftest import register_and_login


def test_caregiver_pairing_code_flow_and_rbac(client):
    p_headers, _, p_prof = register_and_login(client, "bedside_pat@test.com", role="patient", name="Ravi")
    c_headers, _, _ = register_and_login(client, "bedside_cg@test.com", role="caregiver", name="Meera")
    other_cg_headers, _, _ = register_and_login(client, "other_cg@test.com", role="caregiver", name="Other")

    # Link Meera -> Ravi
    assert (
        client.post(
            "/api/patient/caregivers/link",
            headers=p_headers,
            json={"caregiver_email": "bedside_cg@test.com"},
        ).status_code
        == 201
    )

    # Unlinked caregiver MUST NOT generate pairing codes or launch bedside mode
    assert (
        client.post(
            f"/api/caregiver/patients/{p_prof['id']}/pairing-code",
            headers=other_cg_headers,
            json={"exit_pin": "2468"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/caregiver/patients/{p_prof['id']}/launch-bedside",
            headers=other_cg_headers,
            json={"exit_pin": "2468"},
        ).status_code
        == 403
    )

    # Linked caregiver generates a 6-digit pairing code
    gen = client.post(
        f"/api/caregiver/patients/{p_prof['id']}/pairing-code",
        headers=c_headers,
        json={"exit_pin": "2468", "device_label": "Ward Tablet 2"},
    )
    assert gen.status_code == 201, gen.get_json()
    code = gen.get_json()["data"]["code"]
    assert len(code) == 6 and code.isdigit()

    # Patient bedside tablet pairs ONCE without typing email or password
    paired = client.post("/api/auth/pair-bedside", json={"code": code})
    assert paired.status_code == 200, paired.get_json()
    pdata = paired.get_json()["data"]
    assert pdata["bedside_mode"] is True
    assert pdata["device_label"] == "Ward Tablet 2"
    bedside_headers = {"Authorization": f"Bearer {pdata['access_token']}"}

    # Reusing the same code MUST fail
    reuse = client.post("/api/auth/pair-bedside", json={"code": code})
    assert reuse.status_code == 400

    # Paired token can access patient endpoints
    me = client.get("/api/auth/me", headers=bedside_headers)
    assert me.status_code == 200
    assert me.get_json()["data"]["user"]["email"] == "bedside_pat@test.com"

    # Exit PIN check enforces configured caregiver PIN
    bad_pin = client.post(
        "/api/auth/verify-bedside-pin",
        headers=bedside_headers,
        json={"pin": "0000"},
    )
    assert bad_pin.status_code == 403

    good_pin = client.post(
        "/api/auth/verify-bedside-pin",
        headers=bedside_headers,
        json={"pin": "2468"},
    )
    assert good_pin.status_code == 200
    assert good_pin.get_json()["data"]["verified"] is True


def test_caregiver_one_tap_launch_bedside(client):
    p_headers, _, p_prof = register_and_login(client, "tap_pat@test.com", role="patient")
    c_headers, _, _ = register_and_login(client, "tap_cg@test.com", role="caregiver")
    client.post(
        "/api/patient/caregivers/link",
        headers=p_headers,
        json={"caregiver_email": "tap_cg@test.com"},
    )

    bad_pin_fmt = client.post(
        f"/api/caregiver/patients/{p_prof['id']}/launch-bedside",
        headers=c_headers,
        json={"exit_pin": "ab"},
    )
    assert bad_pin_fmt.status_code == 400

    launched = client.post(
        f"/api/caregiver/patients/{p_prof['id']}/launch-bedside",
        headers=c_headers,
        json={"exit_pin": "5678", "device_label": "Home iPad"},
    )
    assert launched.status_code == 200, launched.get_json()
    ldata = launched.get_json()["data"]
    assert ldata["bedside_mode"] is True
    b_headers = {"Authorization": f"Bearer {ldata['access_token']}"}
    assert (
        client.post("/api/auth/verify-bedside-pin", headers=b_headers, json={"pin": "5678"}).status_code
        == 200
    )
