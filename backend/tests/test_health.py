"""Tests for GET /api/v1/health."""

from datetime import datetime


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["api_version"] == "0.1.0"
    assert body["schema_version"] == "0001_master_data"
    assert datetime.fromisoformat(body["time"])
