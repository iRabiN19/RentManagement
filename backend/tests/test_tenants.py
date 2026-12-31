"""Tests for tenants endpoints."""

from conftest import auth_headers
from phase9_helpers import make_property, make_tenant, make_unit, start_agreement


def test_tenants_require_auth(client):
    assert client.get("/api/v1/tenants").status_code == 401


def test_create_edit_and_detail_without_agreement(client, owner):
    token = owner["token"]
    headers = auth_headers(token)
    created = make_tenant(client, token, phone="9800000001", address="Lalitpur")
    assert created["full_name"] == "Sita Sharma"
    assert created["is_former"] is False
    assert created["current_agreement"] is None

    edited = client.patch(
        f"/api/v1/tenants/{created['id']}", json={"notes": "Good payer"}, headers=headers
    )
    assert edited.status_code == 200 and edited.json()["notes"] == "Good payer"
    detail = client.get(f"/api/v1/tenants/{created['id']}", headers=headers)
    assert detail.status_code == 200
    assert client.get("/api/v1/tenants/999", headers=headers).status_code == 404


def test_list_search_and_status_filter(client, owner):
    token = owner["token"]
    headers = auth_headers(token)
    sita = make_tenant(client, token, "Sita Sharma", phone="9800000001")
    hari = make_tenant(client, token, "Hari Thapa", phone="9811111111")
    assert {t["id"] for t in client.get("/api/v1/tenants", headers=headers).json()["items"]} == {
        sita["id"], hari["id"]
    }
    by_name = client.get("/api/v1/tenants?q=SIT", headers=headers).json()
    assert [t["full_name"] for t in by_name["items"]] == ["Sita Sharma"]
    by_phone = client.get("/api/v1/tenants?q=9800", headers=headers).json()
    assert [t["id"] for t in by_phone["items"]] == [sita["id"]]

    client.post(f"/api/v1/tenants/{hari['id']}/archive", headers=headers)
    active = client.get("/api/v1/tenants", headers=headers).json()
    assert [t["id"] for t in active["items"]] == [sita["id"]]
    former = client.get("/api/v1/tenants?status=former", headers=headers).json()
    assert [t["id"] for t in former["items"]] == [hari["id"]]
    everyone = client.get("/api/v1/tenants?status=all", headers=headers).json()
    assert everyone["total"] == 2


def test_current_agreement_summary_and_archive_rule(client, owner):
    token = owner["token"]
    headers = auth_headers(token)
    prop = make_property(client, token, "Ghar 1")
    unit = make_unit(client, token, prop["id"], label="Flat 2B")
    tenant = make_tenant(client, token)
    started = start_agreement(
        client, token, tenant["id"], unit["id"],
        electricity_enabled=True, electricity_start_reading="1200",
        water_enabled=True, water_amount="500", waste_enabled=True, waste_amount="300",
    )
    assert started.status_code == 201
    detail = client.get(f"/api/v1/tenants/{tenant['id']}", headers=headers).json()
    summary = detail["current_agreement"]
    assert summary["unit_label"] == "Flat 2B"
    assert summary["property_name"] == "Ghar 1"
    assert summary["monthly_rent"] == "9000.00"
    assert summary["electricity_start_reading"] == "1200.00"
    assert summary["water_amount"] == "500.00"
    row = client.get("/api/v1/tenants", headers=headers).json()["items"][0]
    assert row["current_unit"] == "Flat 2B" and row["current_property"] == "Ghar 1"

    refused = client.post(f"/api/v1/tenants/{tenant['id']}/archive", headers=headers)
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "TENANT_HAS_ACTIVE_AGREEMENT"


def test_terminating_does_not_mark_tenant_former(client, owner):
    token = owner["token"]
    headers = auth_headers(token)
    prop = make_property(client, token)
    unit = make_unit(client, token, prop["id"])
    tenant = make_tenant(client, token)
    started = start_agreement(client, token, tenant["id"], unit["id"]).json()
    client.post(
        f"/api/v1/agreements/{started['id']}/terminate",
        json={"end_date_ad": "2025-05-14"},
        headers=headers,
    )
    listed = client.get("/api/v1/tenants", headers=headers).json()["items"]
    assert listed[0]["id"] == tenant["id"] and listed[0]["current_agreement_id"] is None
    assert client.post(f"/api/v1/tenants/{tenant['id']}/archive", headers=headers).status_code == 200
