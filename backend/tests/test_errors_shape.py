"""Tests for the single error body shape, the loopback gate and 500 safety."""

from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api.deps import loopback_guard
from app.api.errors import ApiError
from app.main import create_app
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


def test_loopback_guard_rejects_non_local_caller():
    request = SimpleNamespace(client=SimpleNamespace(host="192.168.1.50"))
    try:
        loopback_guard(request)
    except ApiError as error:
        assert error.status_code == 401
        assert error.code == "DEVICE_TOKEN_REQUIRED"
    else:
        raise AssertionError("loopback_guard did not reject a non-local caller")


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
