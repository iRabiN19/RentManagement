"""Tests for payment allocations in the ledger and due detail."""

from datetime import date
from decimal import Decimal

import pytest

from app.db.models import Payment, PaymentAllocation
from conftest import auth_headers
from phase9_helpers import setup_one, start_agreement


@pytest.fixture(autouse=True)
def fake_today(monkeypatch):
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-04-14")


def _setup_due(client, token, monthly_rent="9000"):
    _, unit, tenant = setup_one(client, token)
    agreement = start_agreement(
        client, token, tenant["id"], unit["id"], monthly_rent=monthly_rent
    ).json()
    due = client.get(
        "/api/v1/dues", params={"bs_year": 2082, "bs_month": 1}, headers=auth_headers(token)
    ).json()["items"][0]
    return agreement, due


def _add_payment(db, agreement_id, due_id, amount, receipt_no, voided=False):
    payment = Payment(
        receipt_no=receipt_no,
        agreement_id=agreement_id,
        payment_date_ad=date(2025, 4, 14),
        total_amount=Decimal(amount),
        method="cash",
        voided_at=date(2025, 4, 15) if voided else None,
        void_reason="wrong entry" if voided else None,
    )
    db.add(payment)
    db.flush()
    db.add(
        PaymentAllocation(
            payment_id=payment.id, rent_due_id=due_id, amount=Decimal(amount)
        )
    )
    db.commit()
    return payment


def test_partial_payment_updates_ledger_and_detail(client, owner, db):
    token = owner["token"]
    agreement, due = _setup_due(client, token)
    _add_payment(db, agreement["id"], due["id"], "4000", "2082-0001")
    ledger = client.get(
        f"/api/v1/agreements/{agreement['id']}/ledger", headers=auth_headers(token)
    ).json()
    item = ledger["items"][0]
    assert item["paid_total"] == "4000.00"
    assert item["balance"] == "5000.00"
    assert item["status"] == "partly_paid"
    assert ledger["totals"]["paid"] == "4000.00"
    assert ledger["totals"]["balance"] == "5000.00"

    detail = client.get(f"/api/v1/rent-dues/{due['id']}", headers=auth_headers(token)).json()
    assert detail["paid_total"] == "4000.00"
    assert detail["allocations"] == [
        {
            "payment_id": detail["allocations"][0]["payment_id"],
            "receipt_no": "2082-0001",
            "payment_date_ad": "2025-04-14",
            "amount": "4000.00",
            "is_void": False,
        }
    ]


def test_full_payment_marks_due_paid(client, owner, db):
    token = owner["token"]
    agreement, due = _setup_due(client, token)
    _add_payment(db, agreement["id"], due["id"], "9000", "2082-0002")
    detail = client.get(f"/api/v1/rent-dues/{due['id']}", headers=auth_headers(token)).json()
    assert detail["balance"] == "0.00"
    assert detail["status"] == "paid"


def test_discount_and_payment_marks_paid_with_discount(client, owner, db):
    token = owner["token"]
    agreement, due = _setup_due(client, token)
    client.post(
        f"/api/v1/rent-dues/{due['id']}/discounts",
        json={"amount": "1000", "reason": "waiver"},
        headers=auth_headers(token),
    )
    _add_payment(db, agreement["id"], due["id"], "8000", "2082-0003")
    detail = client.get(f"/api/v1/rent-dues/{due['id']}", headers=auth_headers(token)).json()
    assert detail["discounts_total"] == "1000.00"
    assert detail["paid_total"] == "8000.00"
    assert detail["balance"] == "0.00"
    assert detail["status"] == "paid_with_discount"


def test_void_payment_is_excluded_but_stays_in_detail(client, owner, db):
    token = owner["token"]
    agreement, due = _setup_due(client, token)
    _add_payment(db, agreement["id"], due["id"], "9000", "2082-0004", voided=True)
    ledger = client.get(
        f"/api/v1/agreements/{agreement['id']}/ledger", headers=auth_headers(token)
    ).json()
    item = ledger["items"][0]
    assert item["paid_total"] == "0.00"
    assert item["balance"] == "9000.00"
    assert item["status"] == "unpaid"
    detail = client.get(f"/api/v1/rent-dues/{due['id']}", headers=auth_headers(token)).json()
    assert detail["allocations"][0]["is_void"] is True
    assert detail["allocations"][0]["amount"] == "9000.00"
