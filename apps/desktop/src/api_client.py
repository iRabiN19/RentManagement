"""HTTP client for the desktop app. All API calls go through this class."""

from typing import Any

import httpx

from src.config import https_verify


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
        verify = https_verify() if transport is None and base_url.startswith("https") else True
        self._http = httpx.Client(
            base_url=base_url, timeout=10.0, transport=transport, verify=verify
        )
        self.token = token

    def close(self) -> None:
        self._http.close()

    def _headers(self) -> dict[str, str]:
        headers: dict[str, str] = {}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        try:
            from src.labels import get_language

            headers["Accept-Language"] = get_language()
        except Exception:
            pass
        return headers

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

    def _request_bytes(self, path: str) -> bytes:
        try:
            response = self._http.get(path, headers=self._headers())
        except httpx.HTTPError as exc:
            raise ApiUnreachable(str(exc)) from exc
        if response.status_code >= 400:
            try:
                body = response.json()
            except ValueError:
                body = None
            error = (body or {}).get("error", {})
            raise ApiError(
                response.status_code,
                error.get("code", "BAD_RESPONSE"),
                error.get("params", {}),
                error.get("message", ""),
            )
        return response.content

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

    # Properties
    def list_properties(self, include_archived: bool = False) -> dict[str, Any]:
        suffix = "?include_archived=true" if include_archived else ""
        return self._request("GET", f"/api/v1/properties{suffix}")

    def create_property(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/properties", payload)

    def update_property(self, property_id: int, changes: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/api/v1/properties/{property_id}", changes)

    def archive_property(self, property_id: int) -> dict[str, Any]:
        return self._request("POST", f"/api/v1/properties/{property_id}/archive")

    # Units
    def list_property_units(
        self, property_id: int, include_archived: bool = False
    ) -> dict[str, Any]:
        suffix = "?include_archived=true" if include_archived else ""
        return self._request("GET", f"/api/v1/properties/{property_id}/units{suffix}")

    def list_units(
        self,
        status: str | None = None,
        property_id: int | None = None,
        include_archived: bool = False,
    ) -> dict[str, Any]:
        params: list[str] = []
        if status:
            params.append(f"status={status}")
        if property_id is not None:
            params.append(f"property_id={property_id}")
        if include_archived:
            params.append("include_archived=true")
        suffix = "?" + "&".join(params) if params else ""
        return self._request("GET", f"/api/v1/units{suffix}")

    def create_unit(self, property_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/api/v1/properties/{property_id}/units", payload)

    def update_unit(self, unit_id: int, changes: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/api/v1/units/{unit_id}", changes)

    def archive_unit(self, unit_id: int) -> dict[str, Any]:
        return self._request("POST", f"/api/v1/units/{unit_id}/archive")

    # Tenants
    def list_tenants(self, status: str = "active", q: str = "") -> dict[str, Any]:
        params = [f"status={status}"]
        if q.strip():
            params.append(f"q={q.strip()}")
        return self._request("GET", "/api/v1/tenants?" + "&".join(params))

    def create_tenant(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/tenants", payload)

    def get_tenant(self, tenant_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/tenants/{tenant_id}")

    def update_tenant(self, tenant_id: int, changes: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/api/v1/tenants/{tenant_id}", changes)

    def archive_tenant(self, tenant_id: int) -> dict[str, Any]:
        return self._request("POST", f"/api/v1/tenants/{tenant_id}/archive")

    # Agreements
    def list_agreements(
        self, status: str = "active", tenant_id: int | None = None, unit_id: int | None = None
    ) -> dict[str, Any]:
        params = [f"status={status}"]
        if tenant_id is not None:
            params.append(f"tenant_id={tenant_id}")
        if unit_id is not None:
            params.append(f"unit_id={unit_id}")
        return self._request("GET", "/api/v1/agreements?" + "&".join(params))

    def create_agreement(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/agreements", payload)

    def get_agreement(self, agreement_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/agreements/{agreement_id}")

    def update_agreement(self, agreement_id: int, changes: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/api/v1/agreements/{agreement_id}", changes)

    def terminate_agreement(
        self, agreement_id: int, end_date_ad: str, reason: str | None = None
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/agreements/{agreement_id}/terminate",
            {"end_date_ad": end_date_ad, "reason": reason},
        )

    # Dues, ledger, readings, rent changes and discounts
    def get_today_calendar(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/calendar/today")

    def list_dues(
        self,
        bs_year: int,
        bs_month: int,
        status: str | None = None,
        property_id: int | None = None,
        q: str | None = None,
    ) -> dict[str, Any]:
        params = [f"bs_year={bs_year}", f"bs_month={bs_month}"]
        if status:
            params.append(f"status={status}")
        if property_id is not None:
            params.append(f"property_id={property_id}")
        if q and q.strip():
            params.append(f"q={q.strip()}")
        return self._request("GET", "/api/v1/dues?" + "&".join(params))

    def outstanding_dues(self, as_of: str | None = None) -> dict[str, Any]:
        suffix = f"?as_of={as_of}" if as_of else ""
        return self._request("GET", f"/api/v1/dues/outstanding{suffix}")

    def get_due(self, due_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/rent-dues/{due_id}")

    def get_ledger(self, agreement_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/agreements/{agreement_id}/ledger")

    def create_rent_change(self, agreement_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/api/v1/agreements/{agreement_id}/rent-changes", payload)

    def list_readings(self, agreement_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/agreements/{agreement_id}/readings")

    def create_reading(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/meter-readings", payload)

    def correct_reading(self, reading_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/api/v1/meter-readings/{reading_id}", payload)

    def add_discount(self, due_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/api/v1/rent-dues/{due_id}/discounts", payload)

    def void_discount(self, discount_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/api/v1/discounts/{discount_id}/void", payload)

    # Legacy ledger review
    def list_legacy_ledger(
        self,
        status: str | None = None,
        page: int | None = None,
        q: str | None = None,
    ) -> dict[str, Any]:
        params: list[str] = []
        if status:
            params.append(f"status={status}")
        if page is not None:
            params.append(f"page={page}")
        if q and q.strip():
            from urllib.parse import quote_plus

            params.append(f"q={quote_plus(q.strip())}")
        suffix = "?" + "&".join(params) if params else ""
        return self._request("GET", f"/api/v1/legacy-ledger{suffix}")

    def update_legacy_ledger(self, row_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/api/v1/legacy-ledger/{row_id}", payload)

    # Payments and receipts
    def list_payments(self, include_void: bool = True, q: str = "") -> dict[str, Any]:
        from urllib.parse import quote_plus

        params = [f"include_void={'true' if include_void else 'false'}"]
        if q.strip():
            params.append(f"q={quote_plus(q.strip())}")
        return self._request("GET", "/api/v1/payments?" + "&".join(params))

    def get_payment(self, payment_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/payments/{payment_id}")

    def get_receipt_pdf(
        self, payment_id: int, lang: str = "ne", duplicate: bool = False
    ) -> bytes:
        from urllib.parse import urlencode

        params = {"lang": lang}
        if duplicate:
            params["mark"] = "duplicate"
        return self._request_bytes(
            f"/api/v1/payments/{payment_id}/receipt.pdf?{urlencode(params)}"
        )

    def create_payment(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/payments", payload)

    def void_payment(self, payment_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/api/v1/payments/{payment_id}/void", payload)
