"""Tests for meter reading entry and correction."""

import pytest

from conftest import auth_headers
from phase9_helpers import make_property, make_tenant, make_unit, setup_one, start_agreement


@pytest.fixture(autouse=True)
def fake_today(monkeypatch):
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-04-14")


def _agreement(client, token, **overrides):
    _, unit, tenant = setup_one(client, token)
    payload = {
        "electricity_enabled": True,
        "electricity_start_reading": "1200",
        "water_enabled": True,
        "water_amount": "500",
        "waste_enabled": True,
        "waste_amount": "300",
    }
    payload.update(overrides)
    response = start_agreement(client, token, tenant["id"], unit["id"], **payload)
    assert response.status_code == 201, response.text
    return response.json()


def _enter(client, token, agreement_id, year, month, reading):
    return client.post(
        "/api/v1/meter-readings",
        json={
            "agreement_id": agreement_id,
            "bs_year": year,
            "bs_month": month,
            "new_reading": reading,
        },
        headers=auth_headers(token),
    )


def test_first_reading_and_rate_is_stored(client, owner, monkeypatch):
    token = owner["token"]
    agreement = _agreement(client, token)
    response = _enter(client, token, agreement["id"], 2082, 1, "1250")
    assert response.status_code == 201, response.text
    body = response.json()
    reading = body["reading"]
    assert reading["previous_reading"] == "1200.00"
    assert reading["new_reading"] == "1250.00"
    assert reading["units_used"] == "50.00"
    assert reading["rate_per_unit"] == "15.00"
    assert reading["amount"] == "750.00"
    assert body["due"]["electricity_amount"] == "750.00"
    assert body["due"]["reading_pending"] is False
    assert body["due"]["balance"] == "10550.00"

    client.put(
        "/api/v1/settings",
        json={"electricity_rate_per_unit": "16"},
        headers=auth_headers(token),
    )
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-05-15")
    second = _enter(client, token, agreement["id"], 2082, 2, "1300")
    assert second.status_code == 201, second.text
    assert second.json()["reading"]["rate_per_unit"] == "16.00"
    assert second.json()["reading"]["amount"] == "800.00"
    month_one = client.get(
        "/api/v1/dues", params={"bs_year": 2082, "bs_month": 1}, headers=auth_headers(token)
    ).json()["items"][0]
    assert month_one["electricity_amount"] == "750.00"


def test_reading_refusals(client, owner, monkeypatch):
    token = owner["token"]
    agreement = _agreement(client, token)
    first = _enter(client, token, agreement["id"], 2082, 1, "1250")
    assert first.status_code == 201
    duplicate = _enter(client, token, agreement["id"], 2082, 1, "1260")
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "READING_EXISTS"
    lower = _enter(client, token, agreement["id"], 2082, 1, "1200")
    assert lower.status_code == 409
    assert lower.json()["error"]["code"] == "READING_EXISTS"
    future = _enter(client, token, agreement["id"], 2082, 3, "1300")
    assert future.status_code == 400
    assert future.json()["error"]["code"] == "READING_MONTH_FUTURE"
    before = _enter(client, token, agreement["id"], 2081, 12, "1300")
    assert before.status_code == 400
    assert before.json()["error"]["code"] == "READING_MONTH_BEFORE_START"

    prop2 = make_property(client, token, "Ghar 2")
    unit2 = make_unit(client, token, prop2["id"], label="Flat 3C")
    tenant2 = make_tenant(client, token, "Hari Thapa")
    no_elec = start_agreement(client, token, tenant2["id"], unit2["id"]).json()
    response = _enter(client, token, no_elec["id"], 2082, 1, "10")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "ELECTRICITY_NOT_ENABLED"


def test_new_reading_lower_returns_previous(client, owner, monkeypatch):
    token = owner["token"]
    agreement = _agreement(client, token)
    _enter(client, token, agreement["id"], 2082, 1, "1250")
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-05-15")
    response = _enter(client, token, agreement["id"], 2082, 2, "1200")
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "NEW_READING_LOWER"
    assert error["params"]["previous"] == "1250.00"


def test_correction_recalculates_chain_and_breaks_when_needed(client, owner, monkeypatch):
    token = owner["token"]
    agreement = _agreement(client, token)
    _enter(client, token, agreement["id"], 2082, 1, "1250")
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-05-15")
    _enter(client, token, agreement["id"], 2082, 2, "1300")
    readings = client.get(
        f"/api/v1/agreements/{agreement['id']}/readings", headers=auth_headers(token)
    ).json()["items"]
    first_id = readings[0]["id"]
    response = client.patch(
        f"/api/v1/meter-readings/{first_id}",
        json={"new_reading": "1260", "reason": "misread"},
        headers=auth_headers(token),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["reading"]["units_used"] == "60.00"
    assert body["reading"]["amount"] == "900.00"
    assert body["reading"]["correction_reason"] == "misread"
    assert len(body["affected_months"]) == 2
    second = body["affected_months"][1]
    assert second["electricity_amount"] == "600.00"

    breaks = client.patch(
        f"/api/v1/meter-readings/{first_id}",
        json={"new_reading": "1310", "reason": "too high"},
        headers=auth_headers(token),
    )
    assert breaks.status_code == 400
    assert breaks.json()["error"]["code"] == "CORRECTION_BREAKS_CHAIN"
    assert breaks.json()["error"]["params"]["month"] == "Jestha 2082"
    readings_after = client.get(
        f"/api/v1/agreements/{agreement['id']}/readings", headers=auth_headers(token)
    ).json()["items"]
    assert readings_after[0]["new_reading"] == "1260.00"


def test_reading_month_after_end_and_missing_reason(client, owner, monkeypatch):
    token = owner["token"]
    agreement = _agreement(client, token)
    _enter(client, token, agreement["id"], 2082, 1, "1250")
    readings = client.get(
        f"/api/v1/agreements/{agreement['id']}/readings", headers=auth_headers(token)
    ).json()["items"]
    missing_reason = client.patch(
        f"/api/v1/meter-readings/{readings[0]['id']}",
        json={"new_reading": "1260"},
        headers=auth_headers(token),
    )
    assert missing_reason.status_code == 422
    assert missing_reason.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "reason" in missing_reason.json()["error"]["params"]["fields"]
    client.post(
        f"/api/v1/agreements/{agreement['id']}/terminate",
        json={"end_date_ad": "2025-04-14"},
        headers=auth_headers(token),
    )
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-05-15")
    after_end = _enter(client, token, agreement["id"], 2082, 2, "1300")
    assert after_end.status_code == 400
    assert after_end.json()["error"]["code"] == "READING_MONTH_AFTER_END"
