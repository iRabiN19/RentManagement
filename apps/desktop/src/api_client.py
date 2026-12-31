"""HTTP client for the desktop app. All API calls go through this class."""

from pathlib import Path
from typing import Any

import httpx

from src.config import cert_file


class ApiError(Exception):
    """The server answered with the standard error body."""

    def __init__(self, status: int, code: str, params: dict[str, Any], message: str) -> None:
        super().__init__(f"{status} {code}")
        self.status = status
        self.code = code
        self.params = params
        self.message = message


class ApiUnreachable(Exception):
    """The server did not answer (not running, wrong address, timeout)."""


class ApiClient:
    def __init__(self, base_url: str, token: str | None = None, transport=None) -> None:
        verify: bool | str = True
        if transport is None and base_url.startswith("https") and Path(cert_file()).is_file():
            verify = cert_file()
        self._http = httpx.Client(
            base_url=base_url, timeout=10.0, transport=transport, verify=verify
        )
        self.token = token

    def close(self) -> None:
        self._http.close()

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    def _request(self, method: str, path: str, json: dict[str, Any] | None = None) -> Any:
        try:
            response = self._http.request(method, path, json=json, headers=self._headers())
        except httpx.HTTPError as exc:
            raise ApiUnreachable(str(exc)) from exc
        if response.status_code == 204:
            return None
        try:
            body = response.json()
        except ValueError:
            body = None
        if response.status_code >= 400:
            error = (body or {}).get("error", {})
            raise ApiError(
                response.status_code,
                error.get("code", "BAD_RESPONSE"),
                error.get("params", {}),
                error.get("message", ""),
            )
        if body is None:
            raise ApiError(
                response.status_code, "BAD_RESPONSE", {}, "Server sent an unexpected response"
            )
        return body

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/health")

    def setup_owner(self, username: str, display_name: str, password: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/setup/owner",
            {"username": username, "display_name": display_name, "password": password},
        )

    def login(self, username: str, password: str) -> dict[str, Any]:
        return self._request(
            "POST", "/api/v1/auth/login", {"username": username, "password": password}
        )

    def logout(self) -> None:
        self._request("POST", "/api/v1/auth/logout")

    def me(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/auth/me")

    def change_password(self, old_password: str, new_password: str) -> None:
        self._request(
            "POST",
            "/api/v1/auth/change-password",
            {"old_password": old_password, "new_password": new_password},
        )

    def get_settings(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/settings")["settings"]

    def update_settings(self, changes: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", "/api/v1/settings", changes)["settings"]

    def create_pairing_session(self) -> dict[str, Any]:
        return self._request("POST", "/api/v1/pairing/sessions")

    def list_devices(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/devices")

    def revoke_device(self, device_id: int) -> None:
        self._request("POST", f"/api/v1/devices/{device_id}/revoke")
