"""Focused tests for concurrent payment recording and voiding."""

import threading
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Payment, RentDue, User
from app.services.payments import record_payment, void_payment
from conftest import auth_headers
from phase9_helpers import setup_one, start_agreement


@pytest.fixture(autouse=True)
def fake_today(monkeypatch):
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-05-15")


def _setup(client, token):
    _, unit, tenant = setup_one(client, token)
    agreement = start_agreement(client, token, tenant["id"], unit["id"]).json()
    dues = client.get(
        f"/api/v1/agreements/{agreement['id']}/ledger", headers=auth_headers(token)
    ).json()["items"]
    return agreement, dues[0]["id"]


def test_concurrent_payment_recording_on_same_agreement(client, owner, test_engine):
    token = owner["token"]
    user_id = owner["user"]["id"]
    agreement, due_id = _setup(client, token)

    results = []
    guard = threading.Lock()

    def worker():
        session = Session(test_engine)
        try:
            user = session.get(User, user_id)
            detail = record_payment(
                session,
                agreement["id"],
                date(2025, 5, 15),
                [{"rent_due_id": due_id, "amount": "9000"}],
                None,
                user,
            )
            with guard:
                results.append(("ok", detail["id"]))
        except Exception as exc:  # noqa: BLE001
            with guard:
                results.append(("err", getattr(exc, "code", type(exc).__name__)))
        finally:
            session.close()

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sum(1 for item in results if item[0] == "ok") == 1
    assert sum(1 for item in results if item[0] == "err") == 1
    assert [item for item in results if item[0] == "err"][0][1] == "ALLOCATION_EXCEEDS_BALANCE"

    session = Session(test_engine)
    try:
        payments = session.scalars(
            select(Payment).where(Payment.agreement_id == agreement["id"])
        ).all()
        assert len(payments) == 1
        assert payments[0].total_amount == Decimal("9000.00")
    finally:
        session.close()


def test_concurrent_voiding_of_same_payment(client, owner, test_engine):
    token = owner["token"]
    user_id = owner["user"]["id"]
    agreement, due_id = _setup(client, token)

    session = Session(test_engine)
    try:
        user = session.get(User, user_id)
        detail = record_payment(
            session,
            agreement["id"],
            date(2025, 5, 15),
            [{"rent_due_id": due_id, "amount": "1000"}],
            None,
            user,
        )
        payment_id = detail["id"]
    finally:
        session.close()

    results = []
    guard = threading.Lock()

    def worker():
        session = Session(test_engine)
        try:
            user = session.get(User, user_id)
            void_payment(session, payment_id, "wrong entry", user)
            with guard:
                results.append("ok")
        except Exception as exc:  # noqa: BLE001
            with guard:
                results.append(getattr(exc, "code", type(exc).__name__))
        finally:
            session.close()

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert results.count("ok") == 1
    assert results.count("PAYMENT_ALREADY_VOIDED") == 1

    session = Session(test_engine)
    try:
        payment = session.get(Payment, payment_id)
        assert payment is not None
        assert payment.voided_at is not None
    finally:
        session.close()
