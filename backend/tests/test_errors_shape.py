"""Tests for the single error body shape, the loopback gate and 500 safety."""

from fastapi.testclient import TestClient

from app.main import create_app
from rentcore.errors import RuleViolation
from conftest import auth_headers

PASSWORD = "test-password-1"


def assert_error_shape(response, code):
    body = response.json()
    assert set(body) == {"error"}
    error = body["error"]
    assert set(error) == {"code", "params", "message"}
    assert error["code"] == code
    assert isinstance(error["params"], dict)
    assert isinstance(error["message"], str) and error["message"]


def test_401_shape(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert_error_shape(response, "NOT_AUTHENTICATED")


def test_409_shape(client, owner):
    for _ in range(2):
        response = client.post(
            "/api/v1/users",
            headers=auth_headers(owner["token"]),
            json={"username": "sita", "display_name": "Sita", "password": PASSWORD},
        )
    assert response.status_code == 409
    assert_error_shape(response, "USERNAME_TAKEN")


def test_422_shape(client, owner):
    response = client.post(
        "/api/v1/users",
        headers=auth_headers(owner["token"]),
        json={},
    )
    assert response.status_code == 422
    assert_error_shape(response, "VALIDATION_ERROR")
    assert set(response.json()["error"]["params"]["fields"]) == {
        "username",
        "display_name",
        "password",
    }


def test_non_local_caller_is_rejected_on_every_route(app, owner):
    # Router dependency runs before route code, so even /health and /setup/owner
    # answer with the loopback gate error for a non-local caller.
    with TestClient(app, client=("192.168.1.50", 50000)) as remote:
        health = remote.get("/api/v1/health")
        setup = remote.post(
            "/api/v1/setup/owner",
            json={"username": "ram", "display_name": "Ram", "password": PASSWORD},
        )
        me = remote.get("/api/v1/auth/me", headers=auth_headers(owner["token"]))
    for response in (health, setup, me):
        assert response.status_code == 401
        assert_error_shape(response, "DEVICE_TOKEN_REQUIRED")


def test_rule_violation_shape(client):
    app = create_app()

    @app.get("/rule-boom")
    def boom():
        raise RuleViolation("NEW_READING_LOWER", amount="100")

    with TestClient(app) as test_client:
        response = test_client.get("/rule-boom")
    assert response.status_code == 400
    assert_error_shape(response, "NEW_READING_LOWER")
    assert response.json()["error"]["params"] == {"amount": "100"}


def test_unexpected_error_hides_details(client):
    app = create_app()

    @app.get("/boom")
    def boom():
        raise RuntimeError("secret detail must not leak")

    with TestClient(app, raise_server_exceptions=False) as test_client:
        response = test_client.get("/boom")
    assert response.status_code == 500
    assert_error_shape(response, "INTERNAL_ERROR")
    assert "secret detail" not in response.text
