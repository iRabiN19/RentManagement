"""Tests for discounts, voids and agreement changes with readings."""

import pytest

from conftest import auth_headers
from phase9_helpers import setup_one, start_agreement


@pytest.fixture(autouse=True)
def fake_today(monkeypatch):
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-04-14")


def _setup(client, token, **overrides):
    _, unit, tenant = setup_one(client, token)
    response = start_agreement(client, token, tenant["id"], unit["id"], **overrides)
    assert response.status_code == 201, response.text
    return response.json()


def _due(client, token, agreement_id):
    ledger = client.get(
        f"/api/v1/agreements/{agreement_id}/ledger", headers=auth_headers(token)
    ).json()
    return ledger["items"][0]


def test_add_discount_changes_balance_and_status(client, owner):
    token = owner["token"]
    agreement = _setup(client, token)
    due = _due(client, token, agreement["id"])
    response = client.post(
        f"/api/v1/rent-dues/{due['id']}/discounts",
        json={"amount": "1000", "reason": "water leak"},
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["discounts_total"] == "1000.00"
    assert body["balance"] == "8000.00"
    assert body["status"] == "partly_paid"
    assert body["discounts"][0]["reason"] == "water leak"
    assert body["discounts"][0]["created_by_name"] == "Owner"


def test_discount_limits_and_validation(client, owner):
    token = owner["token"]
    agreement = _setup(client, token, monthly_rent="1000")
    due = _due(client, token, agreement["id"])
    too_much = client.post(
        f"/api/v1/rent-dues/{due['id']}/discounts",
        json={"amount": "1000.01", "reason": "too much"},
        headers=auth_headers(token),
    )
    assert too_much.status_code == 409
    error = too_much.json()["error"]
    assert error["code"] == "DISCOUNT_EXCEEDS_BALANCE"
    assert error["params"]["balance"] == "1000.00"
    zero = client.post(
        f"/api/v1/rent-dues/{due['id']}/discounts",
        json={"amount": "0", "reason": "zero"},
        headers=auth_headers(token),
    )
    assert zero.status_code == 422
    assert zero.json()["error"]["code"] == "VALIDATION_ERROR"
    blank = client.post(
        f"/api/v1/rent-dues/{due['id']}/discounts",
        json={"amount": "10", "reason": "   "},
        headers=auth_headers(token),
    )
    assert blank.status_code == 422
    assert blank.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "reason" in blank.json()["error"]["params"]["fields"]
    full = client.post(
        f"/api/v1/rent-dues/{due['id']}/discounts",
        json={"amount": "1000", "reason": "full waiver"},
        headers=auth_headers(token),
    )
    assert full.status_code == 201
    assert full.json()["balance"] == "0.00"
    assert full.json()["status"] == "paid_with_discount"


def test_void_discount_restores_balance(client, owner):
    token = owner["token"]
    agreement = _setup(client, token)
    due = _due(client, token, agreement["id"])
    created = client.post(
        f"/api/v1/rent-dues/{due['id']}/discounts",
        json={"amount": "500", "reason": "leak"},
        headers=auth_headers(token),
    ).json()
    discount_id = created["discounts"][0]["id"]
    response = client.post(
        f"/api/v1/discounts/{discount_id}/void",
        json={"reason": "wrong tenant"},
        headers=auth_headers(token),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["balance"] == "9000.00"
    assert body["discounts"][0]["is_void"] is True
    assert body["discounts"][0]["void_reason"] == "wrong tenant"
    again = client.post(
        f"/api/v1/discounts/{discount_id}/void",
        json={"reason": "again"},
        headers=auth_headers(token),
    )
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "DISCOUNT_ALREADY_VOIDED"


def test_patch_agreement_blocks_electricity_changes_after_reading(client, owner):
    token = owner["token"]
    agreement = _setup(
        client,
        token,
        electricity_enabled=True,
        electricity_start_reading="1200",
    )
    client.post(
        "/api/v1/meter-readings",
        json={
            "agreement_id": agreement["id"],
            "bs_year": 2082,
            "bs_month": 1,
            "new_reading": "1250",
        },
        headers=auth_headers(token),
    )
    disable = client.patch(
        f"/api/v1/agreements/{agreement['id']}",
        json={"electricity_enabled": False},
        headers=auth_headers(token),
    )
    assert disable.status_code == 409
    assert disable.json()["error"]["code"] == "ELECTRICITY_HAS_READINGS"
    change_start = client.patch(
        f"/api/v1/agreements/{agreement['id']}",
        json={"electricity_enabled": True, "electricity_start_reading": "1100"},
        headers=auth_headers(token),
    )
    assert change_start.status_code == 409
    assert change_start.json()["error"]["code"] == "ELECTRICITY_HAS_READINGS"


def test_water_amount_change_affects_only_new_dues(client, owner, monkeypatch):
    token = owner["token"]
    agreement = _setup(
        client,
        token,
        water_enabled=True,
        water_amount="500",
        waste_enabled=True,
        waste_amount="300",
    )
    due = _due(client, token, agreement["id"])
    assert due["water_amount"] == "500.00"
    response = client.patch(
        f"/api/v1/agreements/{agreement['id']}",
        json={"water_amount": "700"},
        headers=auth_headers(token),
    )
    assert response.status_code == 200, response.text
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-05-15")
    ledger = client.get(
        f"/api/v1/agreements/{agreement['id']}/ledger", headers=auth_headers(token)
    ).json()
    assert ledger["items"][0]["water_amount"] == "500.00"
    assert ledger["items"][1]["water_amount"] == "700.00"
