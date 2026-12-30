"""Authentication, password hashing, logout revocation, and RBAC tests."""

from __future__ import annotations

from models import User
from tests.conftest import register_and_login


def test_register_hashes_password_and_rejects_weak(client):
    weak = client.post(
        "/api/auth/register",
        json={"email": "weak@test.com", "full_name": "Weak", "password": "short", "role": "patient"},
    )
    assert weak.status_code == 400
    assert weak.get_json()["success"] is False

    headers, user_dict, _ = register_and_login(client, "alice@test.com", role="patient", name="Alice")
    assert user_dict["role"] == "patient"

    db_user = User.query.filter_by(email="alice@test.com").first()
    assert db_user is not None
    assert db_user.password_hash != "SafePass123"
    assert db_user.check_password("SafePass123")

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.get_json()["data"]["user"]["email"] == "alice@test.com"


def test_login_logout_token_revocation(client):
    headers, _, _ = register_and_login(client, "bob@test.com", role="patient")
    bad_login = client.post("/api/auth/login", json={"email": "bob@test.com", "password": "Wrong123"})
    assert bad_login.status_code == 401

    login = client.post("/api/auth/login", json={"email": "bob@test.com", "password": "SafePass123"})
    assert login.status_code == 200
    token_headers = {"Authorization": f"Bearer {login.get_json()['data']['access_token']}"}

    logout = client.post("/api/auth/logout", headers=token_headers)
    assert logout.status_code == 200

    after = client.get("/api/auth/me", headers=token_headers)
    assert after.status_code == 401


def test_rbac_blocks_cross_role_access(client):
    p_headers, _, _ = register_and_login(client, "pat@test.com", role="patient")
    c_headers, _, _ = register_and_login(client, "cg@test.com", role="caregiver")

    assert client.get("/api/caregiver/patients", headers=p_headers).status_code == 403
    assert client.get("/api/patient/profile", headers=c_headers).status_code == 403
    assert client.get("/api/patient/profile").status_code == 401
