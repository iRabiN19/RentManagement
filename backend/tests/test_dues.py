"""Tests for dues generation, ledger, rent changes and status."""

from decimal import Decimal

import pytest

from conftest import auth_headers
from phase9_helpers import make_property, make_tenant, make_unit, setup_one, start_agreement


@pytest.fixture(autouse=True)
def fake_today(monkeypatch):
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-04-14")


def _setup(client, token, **overrides):
    prop, unit, tenant = setup_one(client, token)
    response = start_agreement(client, token, tenant["id"], unit["id"], **overrides)
    assert response.status_code == 201, response.text
    return prop, unit, tenant, response.json()


def test_start_month_due_and_start_date_mid_month(client, owner):
    token = owner["token"]
    prop, unit, tenant = setup_one(client, token)
    response = start_agreement(
        client,
        token,
        tenant["id"],
        unit["id"],
        start_date_ad="2025-04-20",
        water_enabled=True,
        water_amount="500",
        waste_enabled=True,
        waste_amount="300",
        electricity_enabled=True,
        electricity_start_reading="1200",
    )
    assert response.status_code == 201, response.text
    agreement = response.json()
    assert agreement["current_rent"] == "9000.00"
    ledger = client.get(
        f"/api/v1/agreements/{agreement['id']}/ledger", headers=auth_headers(token)
    ).json()
    assert len(ledger["items"]) == 1
    due = ledger["items"][0]
    assert due["month_label_en"] == "Baishakh 2082"
    assert due["due_date_ad"] == "2025-04-20"
    assert due["rent_amount"] == "9000.00"
    assert due["water_amount"] == "500.00"
    assert due["waste_amount"] == "300.00"
    assert due["electricity_amount"] == "0.00"
    assert due["reading_pending"] is True
    assert due["billed"] == "9800.00"
    assert due["balance"] == "9800.00"
    assert due["status"] == "unpaid"


def test_opening_owes_applies_once(client, owner):
    token = owner["token"]
    _, _, _, agreement = _setup(
        client, token, opening_direction="owes", opening_amount="3000"
    )
    ledger = client.get(
        f"/api/v1/agreements/{agreement['id']}/ledger", headers=auth_headers(token)
    ).json()
    assert ledger["items"][0]["opening_applied"] == "3000.00"
    assert ledger["items"][0]["billed"] == "12000.00"


def test_opening_credit_slices_across_months(client, owner, monkeypatch):
    token = owner["token"]
    _, _, _, agreement = _setup(
        client,
        token,
        monthly_rent="12000",
        opening_direction="credit",
        opening_amount="15000",
    )
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-06-15")
    ledger = client.get(
        f"/api/v1/agreements/{agreement['id']}/ledger", headers=auth_headers(token)
    ).json()
    assert [item["opening_applied"] for item in ledger["items"]] == [
        "-12000.00",
        "-3000.00",
        "0.00",
    ]
    assert ledger["opening_credit_remaining"] == "0.00"


def test_ensure_dues_is_idempotent_and_reaches_today(client, owner, monkeypatch):
    token = owner["token"]
    _, _, _, agreement = _setup(client, token)
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-07-17")
    first = client.get(
        "/api/v1/dues", params={"bs_year": 2082, "bs_month": 4}, headers=auth_headers(token)
    ).json()
    assert first["total"] == 1
    ledger = client.get(
        f"/api/v1/agreements/{agreement['id']}/ledger", headers=auth_headers(token)
    ).json()
    assert [item["month_label_en"] for item in ledger["items"]] == [
        "Baishakh 2082",
        "Jestha 2082",
        "Ashadh 2082",
        "Shrawan 2082",
    ]
    second = client.get(
        "/api/v1/dues", params={"bs_year": 2082, "bs_month": 4}, headers=auth_headers(token)
    ).json()
    assert second["total"] == 1


def test_overdue_and_filters(client, owner, monkeypatch):
    token = owner["token"]
    _, _, _, agreement = _setup(client, token)
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-04-21")
    due = client.get(
        "/api/v1/dues", params={"bs_year": 2082, "bs_month": 1}, headers=auth_headers(token)
    ).json()["items"][0]
    assert due["status"] == "overdue"
    assert due["overdue_days"] == 3
    filtered = client.get(
        "/api/v1/dues",
        params={"bs_year": 2082, "bs_month": 1, "q": "sita"},
        headers=auth_headers(token),
    ).json()
    assert filtered["total"] == 1
    assert (
        client.get(
            "/api/v1/dues",
            params={"bs_year": 2082, "bs_month": 1, "q": "nobody"},
            headers=auth_headers(token),
        ).json()["total"]
        == 0
    )
    outstanding = client.get("/api/v1/dues/outstanding", headers=auth_headers(token)).json()
    assert outstanding["total"] == 1
    assert outstanding["items"][0]["id"] == due["id"]


def test_dues_month_validation_and_auth(client, owner):
    token = owner["token"]
    unauth = client.get("/api/v1/dues")
    assert unauth.status_code == 401
    assert unauth.json()["error"]["code"] == "NOT_AUTHENTICATED"
    out_of_range = client.get(
        "/api/v1/dues",
        params={"bs_year": 2060, "bs_month": 1},
        headers=auth_headers(token),
    )
    assert out_of_range.status_code == 400
    assert out_of_range.json()["error"]["code"] == "BS_DATE_OUT_OF_RANGE"
    missing = client.get("/api/v1/dues", headers=auth_headers(token))
    assert missing.status_code == 422
    assert missing.json()["error"]["code"] == "VALIDATION_ERROR"


def test_rent_change_updates_untouched_later_dues(client, owner, monkeypatch):
    token = owner["token"]
    _, _, _, agreement = _setup(client, token)
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-06-15")
    client.get(
        f"/api/v1/agreements/{agreement['id']}/ledger", headers=auth_headers(token)
    )
    response = client.post(
        f"/api/v1/agreements/{agreement['id']}/rent-changes",
        json={
            "effective_bs_year": 2082,
            "effective_bs_month": 2,
            "new_rent": "9500",
            "reason": "annual",
        },
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    assert response.json()["month_label_en"] == "Jestha 2082"
    ledger = client.get(
        f"/api/v1/agreements/{agreement['id']}/ledger", headers=auth_headers(token)
    ).json()
    assert [item["rent_amount"] for item in ledger["items"]] == [
        "9000.00",
        "9500.00",
        "9500.00",
    ]
    detail = client.get(
        f"/api/v1/agreements/{agreement['id']}", headers=auth_headers(token)
    ).json()
    assert detail["current_rent"] == "9500.00"
    assert len(detail["rent_changes"]) == 1


def test_rent_change_conflicts(client, owner, monkeypatch):
    token = owner["token"]
    _, _, _, agreement = _setup(client, token)
    duplicate = client.post(
        f"/api/v1/agreements/{agreement['id']}/rent-changes",
        json={"effective_bs_year": 2082, "effective_bs_month": 1, "new_rent": "9500"},
        headers=auth_headers(token),
    )
    assert duplicate.status_code == 201
    again = client.post(
        f"/api/v1/agreements/{agreement['id']}/rent-changes",
        json={"effective_bs_year": 2082, "effective_bs_month": 1, "new_rent": "9600"},
        headers=auth_headers(token),
    )
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "RENT_CHANGE_EXISTS"
    before = client.post(
        f"/api/v1/agreements/{agreement['id']}/rent-changes",
        json={"effective_bs_year": 2081, "effective_bs_month": 12, "new_rent": "9600"},
        headers=auth_headers(token),
    )
    assert before.status_code == 400
    assert before.json()["error"]["code"] == "RENT_CHANGE_BEFORE_START"

    prop2 = make_property(client, token, "Ghar 2")
    unit2 = make_unit(client, token, prop2["id"], label="Flat 3C")
    tenant2 = make_tenant(client, token, "Hari Thapa")
    other = start_agreement(
        client, token, tenant2["id"], unit2["id"], monthly_rent="10000"
    ).json()
    dues = client.get(
        "/api/v1/dues", params={"bs_year": 2082, "bs_month": 1}, headers=auth_headers(token)
    ).json()["items"]
    due = next(item for item in dues if item["agreement_id"] == other["id"])
    discount = client.post(
        f"/api/v1/rent-dues/{due['id']}/discounts",
        json={"amount": "100", "reason": "leak"},
        headers=auth_headers(token),
    )
    assert discount.status_code == 201
    conflict = client.post(
        f"/api/v1/agreements/{other['id']}/rent-changes",
        json={"effective_bs_year": 2082, "effective_bs_month": 1, "new_rent": "11000"},
        headers=auth_headers(token),
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "RENT_CHANGE_CONFLICT"


def test_terminated_agreement_dues_stop_at_end_month(client, owner, monkeypatch):
    token = owner["token"]
    _, _, _, agreement = _setup(client, token)
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-05-20")
    response = client.post(
        f"/api/v1/agreements/{agreement['id']}/terminate",
        json={"end_date_ad": "2025-05-20", "reason": "left"},
        headers=auth_headers(token),
    )
    assert response.status_code == 200, response.text
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-07-17")
    ledger = client.get(
        f"/api/v1/agreements/{agreement['id']}/ledger", headers=auth_headers(token)
    ).json()
    assert [item["month_label_en"] for item in ledger["items"]] == [
        "Baishakh 2082",
        "Jestha 2082",
    ]
    assert Decimal(ledger["items"][1]["rent_amount"]) == Decimal("9000.00")
