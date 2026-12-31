import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import httpx
import pytest

from src.api_client import ApiClient, ApiError


def make_client(handler):
    transport = httpx.MockTransport(handler)
    return ApiClient("http://testserver", token="tok", transport=transport)


def test_list_devices_returns_payload():
    def handler(request):
        assert request.method == "GET"
        assert request.url.path == "/api/v1/devices"
        assert request.headers.get("authorization") == "Bearer tok"
        return httpx.Response(200, json={"items": [{"id": 1, "name": "Phone A"}], "total": 1})

    client = make_client(handler)
    data = client.list_devices()
    assert data["total"] == 1
    assert data["items"][0]["name"] == "Phone A"
    client._http.close()


def test_list_devices_requires_auth_error():
    def handler(request):
        return httpx.Response(401, json={"error": {"code": "NOT_AUTHENTICATED", "params": {}, "message": "no"}})

    client = make_client(handler)
    with pytest.raises(ApiError) as exc:
        client.list_devices()
    assert exc.value.code == "NOT_AUTHENTICATED"
    client._http.close()


def test_revoke_device_posts_and_no_content():
    seen = {}

    def handler(request):
        seen["method"] = request.method
        seen["path"] = request.url.path
        return httpx.Response(204)

    client = make_client(handler)
    client.revoke_device(7)
    assert seen["method"] == "POST"
    assert seen["path"] == "/api/v1/devices/7/revoke"
    client._http.close()


def test_create_pairing_session_posts_and_returns_code():
    seen = {}

    def handler(request):
        seen["method"] = request.method
        seen["path"] = request.url.path
        seen["auth"] = request.headers.get("authorization")
        return httpx.Response(
            201,
            json={"id": 3, "code": "123456", "expires_at": "2026-12-31T12:05:00"},
        )

    client = make_client(handler)
    session = client.create_pairing_session()
    assert seen == {"method": "POST", "path": "/api/v1/pairing/sessions", "auth": "Bearer tok"}
    assert session["code"] == "123456"
    assert session["expires_at"] == "2026-12-31T12:05:00"
    client._http.close()


def test_revoke_device_not_found():
    def handler(request):
        return httpx.Response(404, json={"error": {"code": "DEVICE_NOT_FOUND", "params": {}, "message": "no"}})

    client = make_client(handler)
    with pytest.raises(ApiError) as exc:
        client.revoke_device(999)
    assert exc.value.code == "DEVICE_NOT_FOUND"
    client._http.close()
