"""Shared pytest fixtures for NeuroVoice backend tests."""

from __future__ import annotations

import pytest

from app import create_app
from extensions import db


@pytest.fixture()
def app():
    application = create_app(config_name="testing", seed_demo=False)
    with application.app_context():
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def register_and_login(client, email: str, role: str = "patient", password: str = "SafePass123", name: str = "Test User"):
    resp = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "full_name": name,
            "password": password,
            "role": role,
            "preferred_language": "en",
        },
    )
    assert resp.status_code == 201, resp.get_json()
    data = resp.get_json()["data"]
    token = data["access_token"]
    return {"Authorization": f"Bearer {token}"}, data["user"], data["profile"]
