"""Tests that the OpenAPI document keeps the bearer security scheme."""

from fastapi.testclient import TestClient

from app.main import create_app


def test_openapi_declares_http_bearer_scheme(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    spec = response.json()

    schemes = spec.get("components", {}).get("securitySchemes", {})
    assert "HTTPBearer" in schemes, "HTTP bearer security scheme must be declared"
    scheme = schemes["HTTPBearer"]
    assert scheme.get("type") == "http"
    assert scheme.get("scheme") == "bearer"


def test_auth_me_requires_bearer_security(client):
    spec = client.get("/openapi.json").json()
    operation = spec["paths"]["/api/v1/auth/me"]["get"]
    security = operation.get("security")
    assert security, "/auth/me must declare a security requirement"
    assert any("HTTPBearer" in entry for entry in security)
