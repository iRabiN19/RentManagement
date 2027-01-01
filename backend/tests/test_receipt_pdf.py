"""API tests for the payment receipt PDF endpoint."""

import pytest

from app.pdf.receipt import receipt_labels
from conftest import auth_headers
from phase9_helpers import setup_one, start_agreement


@pytest.fixture(autouse=True)
def fake_today(monkeypatch):
    monkeypatch.setenv("RENTAPP_FAKE_TODAY", "2025-05-15")


def _payment(client, token):
    _, unit, tenant = setup_one(client, token)
    client.put(
        "/api/v1/settings",
        json={
            "landlord_name": "Ram Bahadur",
            "landlord_address": "Kathmandu",
            "landlord_phone": "9800000000",
        },
        headers=auth_headers(token),
    )
    agreement = start_agreement(client, token, tenant["id"], unit["id"]).json()
    due = client.get(
        f"/api/v1/agreements/{agreement['id']}/ledger", headers=auth_headers(token)
    ).json()["items"][0]
    created = client.post(
        "/api/v1/payments",
        json={
            "agreement_id": agreement["id"],
            "payment_date_ad": "2025-05-15",
            "allocations": [{"rent_due_id": due["id"], "amount": "4000"}],
        },
        headers=auth_headers(token),
    )
    assert created.status_code == 201, created.text
    return created.json()


def test_receipt_pdf_endpoint_returns_pdf(client, owner):
    token = owner["token"]
    payment = _payment(client, token)
    url = f"/api/v1/payments/{payment['id']}/receipt.pdf"

    response = client.get(url, headers=auth_headers(token))
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/pdf")
    assert response.content.startswith(b"%PDF")
    assert 'filename="2082-0001.pdf"' in response.headers["content-disposition"]

    english = client.get(
        url, params={"lang": "en"}, headers=auth_headers(token)
    )
    assert english.status_code == 200
    assert english.content.startswith(b"%PDF")

    duplicate = client.get(
        url, params={"mark": "duplicate"}, headers=auth_headers(token)
    )
    assert duplicate.status_code == 200
    assert 'filename="2082-0001_duplicate.pdf"' in duplicate.headers["content-disposition"]

    bad_lang = client.get(
        url, params={"lang": "fr"}, headers=auth_headers(token)
    )
    assert bad_lang.status_code == 422
    assert bad_lang.json()["error"]["code"] == "VALIDATION_ERROR"


def test_receipt_pdf_for_voided_and_missing_payment(client, owner):
    token = owner["token"]
    payment = _payment(client, token)
    client.post(
        f"/api/v1/payments/{payment['id']}/void",
        json={"reason": "wrong entry"},
        headers=auth_headers(token),
    )
    response = client.get(
        f"/api/v1/payments/{payment['id']}/receipt.pdf",
        headers=auth_headers(token),
    )
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")

    missing = client.get("/api/v1/payments/999999/receipt.pdf", headers=auth_headers(token))
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "PAYMENT_NOT_FOUND"

    unauthorized = client.get(f"/api/v1/payments/{payment['id']}/receipt.pdf")
    assert unauthorized.status_code == 401


def test_receipt_labels_ne_and_en():
    assert receipt_labels("ne")["title"] == "भाडा रसिद"
    assert receipt_labels("en")["title"] == "RENT RECEIPT"
