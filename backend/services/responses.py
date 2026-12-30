"""Consistent JSON response helpers for NeuroVoice REST API."""

from __future__ import annotations

from typing import Any

from flask import jsonify


def ok(data: Any = None, message: str = "OK", status_code: int = 200):
    payload: dict[str, Any] = {"success": True, "message": message}
    if data is not None:
        payload["data"] = data
    return jsonify(payload), status_code


def fail(error: str, status_code: int = 400, details: Any = None):
    payload: dict[str, Any] = {"success": False, "error": error}
    if details is not None:
        payload["details"] = details
    return jsonify(payload), status_code
