"""API tests for recording, listing and voiding payments."""

from decimal import Decimal

import pytest

from conftest import auth_headers
from phase9_helpers import make_property, make_tenant, make_unit, setup_one, start_agreement


@pytest.fixture(autouse=True)
def fake_today(monkeypatch):
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-05-15")


def _setup_two_dues(client, token):
    _, unit, tenant = setup_one(client, token)
    agreement = start_agreement(client, token, tenant["id"], unit["id"]).json()
    dues = client.get(
        f"/api/v1/agreements/{agreement['id']}/ledger", headers=auth_headers(token)
    ).json()["items"]
    assert [(item["bs_year"], item["bs_month"]) for item in dues] == [(2082, 1), (2082, 2)]
    return agreement, dues


def _pay(client, token, agreement_id, allocations, date="2025-05-15", note=None):
    return client.post(
        "/api/v1/payments",
        json={
            "agreement_id": agreement_id,
            "payment_date_ad": date,
            "allocations": allocations,
            "note": note,
        },
        headers=auth_headers(token),
    )


def test_record_payment_splits_across_dues_and_shows_receipt(client, owner):
    token = owner["token"]
    agreement, dues = _setup_two_dues(client, token)
    response = _pay(
        client,
        token,
        agreement["id"],
        [
            {"rent_due_id": dues[0]["id"], "amount": "4000"},
            {"rent_due_id": dues[1]["id"], "amount": "9000"},
        ],
        note="cash in hand",
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["receipt_no"] == "2082-0001"
    assert body["total_amount"] == "13000.00"
    assert body["tenant_name"] == "Sita Sharma"
    assert body["received_by_name"] == "Owner"
    assert body["method"] == "cash"
    assert body["note"] == "cash in hand"
    assert body["is_void"] is False
    assert [(a["month_label_en"], a["amount"]) for a in body["allocations"]] == [
        ("Baishakh 2082", "4000.00"),
        ("Jestha 2082", "9000.00"),
    ]

    detail = client.get(f"/api/v1/payments/{body['id']}", headers=auth_headers(token)).json()
    assert detail["receipt_no"] == "2082-0001"
    ledger = client.get(
        f"/api/v1/agreements/{agreement['id']}/ledger", headers=auth_headers(token)
    ).json()
    assert [item["balance"] for item in ledger["items"]] == ["5000.00", "0.00"]
    assert [item["status"] for item in ledger["items"]] == ["overdue", "paid"]

    listed = client.get("/api/v1/payments", headers=auth_headers(token)).json()
    assert listed["total"] == 1
    assert listed["items"][0]["receipt_no"] == "2082-0001"
    searched = client.get(
        "/api/v1/payments", params={"q": "0001"}, headers=auth_headers(token)
    ).json()
    assert searched["total"] == 1


def test_payment_errors_and_void_restores_balance(client, owner):
    token = owner["token"]
    agreement, dues = _setup_two_dues(client, token)
    due = dues[0]

    future = _pay(
        client, token, agreement["id"], [{"rent_due_id": due["id"], "amount": "1000"}], "2025-05-16"
    )
    assert future.status_code == 400
    assert future.json()["error"]["code"] == "PAYMENT_DATE_IN_FUTURE"

    duplicate = _pay(
        client,
        token,
        agreement["id"],
        [
            {"rent_due_id": due["id"], "amount": "1000"},
            {"rent_due_id": due["id"], "amount": "1000"},
        ],
    )
    assert duplicate.status_code == 400
    assert duplicate.json()["error"]["code"] == "DUPLICATE_ALLOCATION"

    too_much = _pay(
        client, token, agreement["id"], [{"rent_due_id": due["id"], "amount": "9000.01"}]
    )
    assert too_much.status_code == 409
    assert too_much.json()["error"]["code"] == "ALLOCATION_EXCEEDS_BALANCE"
    assert too_much.json()["error"]["params"]["month"] == "Baishakh 2082"

    unauthorized = client.post("/api/v1/payments", json={})
    assert unauthorized.status_code == 401

    created = _pay(
        client, token, agreement["id"], [{"rent_due_id": due["id"], "amount": "9000"}]
    ).json()
    assert created["receipt_no"] == "2082-0001"
    voided = client.post(
        f"/api/v1/payments/{created['id']}/void",
        json={"reason": "wrong entry"},
        headers=auth_headers(token),
    )
    assert voided.status_code == 200
    body = voided.json()
    assert body["is_void"] is True
    assert body["void_reason"] == "wrong entry"
    assert body["voided_by_name"] == "Owner"
    assert body["receipt_no"] == "2082-0001"
    assert len(body["allocations"]) == 1

    ledger = client.get(
        f"/api/v1/agreements/{agreement['id']}/ledger", headers=auth_headers(token)
    ).json()
    assert ledger["items"][0]["balance"] == "9000.00"

    again = client.post(
        f"/api/v1/payments/{created['id']}/void",
        json={"reason": "again"},
        headers=auth_headers(token),
    )
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "PAYMENT_ALREADY_VOIDED"

    hidden = client.get(
        "/api/v1/payments", params={"include_void": False}, headers=auth_headers(token)
    ).json()
    assert hidden["total"] == 0
    shown = client.get("/api/v1/payments", headers=auth_headers(token)).json()
    assert shown["items"][0]["is_void"] is True

    missing = client.post(
        f"/api/v1/payments/{created['id']}/void",
        json={"reason": "  "},
        headers=auth_headers(token),
    )
    assert missing.status_code == 422
    assert missing.json()["error"]["code"] == "VALIDATION_ERROR"


def test_payment_for_due_of_another_agreement_is_refused(client, owner):
    token = owner["token"]
    agreement, dues = _setup_two_dues(client, token)
    prop = make_property(client, token, "Other Ghar")
    unit = make_unit(client, token, prop["id"], label="B1")
    tenant = make_tenant(client, token, "Hari Thapa")
    other = start_agreement(client, token, tenant["id"], unit["id"]).json()
    other_due = client.get(
        f"/api/v1/agreements/{other['id']}/ledger", headers=auth_headers(token)
    ).json()["items"][0]
    response = _pay(
        client,
        token,
        agreement["id"],
        [{"rent_due_id": other_due["id"], "amount": "1000"}],
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "ALLOCATION_DUE_NOT_IN_AGREEMENT"


def test_receipt_numbers_continue_per_bs_year_and_never_reuse_voided(client, owner):
    token = owner["token"]
    agreement, dues = _setup_two_dues(client, token)
    first = _pay(
        client, token, agreement["id"], [{"rent_due_id": dues[0]["id"], "amount": "1000"}]
    ).json()
    assert first["receipt_no"] == "2082-0001"
    client.post(
        f"/api/v1/payments/{first['id']}/void",
        json={"reason": "mistake"},
        headers=auth_headers(token),
    )
    second = _pay(
        client, token, agreement["id"], [{"rent_due_id": dues[0]["id"], "amount": "1000"}]
    ).json()
    assert second["receipt_no"] == "2082-0002"
    past = _pay(
        client,
        token,
        agreement["id"],
        [{"rent_due_id": dues[0]["id"], "amount": "1000"}],
        "2024-05-15",
    ).json()
    assert past["bs_receipt_year"] == 2081
    assert past["receipt_no"] == "2081-0001"
    assert Decimal(past["total_amount"]) == Decimal("1000.00")
