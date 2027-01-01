"""Tests for GET /api/v1/health."""

from datetime import datetime


def test_health_setup_required_when_no_users(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["api_version"] == "0.1.0"
    assert body["schema_version"] == "0006_drop_legacy_import_batch"
    assert body["setup_required"] is True
    assert datetime.fromisoformat(body["time"])


def test_health_setup_not_required_after_user_exists(client, owner):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["setup_required"] is False
