"""Tests for agreements endpoints."""

from datetime import date

from conftest import auth_headers
from phase9_helpers import make_property, make_tenant, make_unit, setup_one, start_agreement


def test_agreements_require_auth(client):
    assert client.get("/api/v1/agreements").status_code == 401


def test_start_agreement_full_and_money_strings(client, owner):
    token = owner["token"]
    prop, unit, tenant = setup_one(client, token)
    response = start_agreement(
        client, token, tenant["id"], unit["id"],
        deposit_amount="9000",
        electricity_enabled=True, electricity_start_reading="1200",
        water_enabled=True, water_amount="500",
        waste_enabled=True, waste_amount="300",
        opening_direction="credit", opening_amount="5000", opening_note="Advance",
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["monthly_rent"] == "9000.00"
    assert data["deposit_amount"] == "9000.00"
    assert data["electricity_start_reading"] == "1200.00"
    assert data["water_amount"] == "500.00"
    assert data["waste_amount"] == "300.00"
    assert data["opening_credit_remaining"] == "5000.00"
    assert data["created_by_name"] == "Owner"
    assert data["tenant"]["full_name"] == "Sita Sharma"
    assert data["unit"]["label"] == "Flat 2B"
    assert data["property"]["name"] == prop["name"]
    assert data["rent_changes"] == []
    for key in ("monthly_rent", "deposit_amount", "opening_amount", "opening_credit_remaining"):
        assert isinstance(data[key], str)

    owes = make_tenant(client, token, "Hari Thapa")
    unit2 = make_unit(client, token, prop["id"], label="Shop 1", unit_type="shop")
    other = start_agreement(
        client, token, owes["id"], unit2["id"],
        opening_direction="owes", opening_amount="1500",
    ).json()
    assert other["opening_credit_remaining"] == "0.00"


def test_unit_and_tenant_conflicts(client, owner):
    token = owner["token"]
    headers = auth_headers(token)
    prop, unit, tenant = setup_one(client, token)
    first = start_agreement(client, token, tenant["id"], unit["id"])
    assert first.status_code == 201

    other_tenant = make_tenant(client, token, "Hari Thapa")
    unit_busy = start_agreement(client, token, other_tenant["id"], unit["id"])
    assert unit_busy.status_code == 409 and unit_busy.json()["error"]["code"] == "UNIT_OCCUPIED"

    unit2 = make_unit(client, token, prop["id"], label="Shop 1", unit_type="shop")
    tenant_busy = start_agreement(client, token, tenant["id"], unit2["id"])
    assert tenant_busy.status_code == 409
    assert tenant_busy.json()["error"]["code"] == "TENANT_HAS_ACTIVE_AGREEMENT"

    missing = start_agreement(client, token, 999, 999)
    assert missing.status_code == 404

    client.post(
        f"/api/v1/agreements/{first.json()['id']}/terminate",
        json={"end_date_ad": "2025-05-14"}, headers=headers,
    )
    again = start_agreement(client, token, other_tenant["id"], unit["id"])
    assert again.status_code == 201


def test_start_validation_rules(client, owner):
    token = owner["token"]
    headers = auth_headers(token)
    prop, unit, tenant = setup_one(client, token)

    no_reading = start_agreement(
        client, token, tenant["id"], unit["id"], electricity_enabled=True
    )
    assert no_reading.status_code == 400
    assert no_reading.json()["error"]["code"] == "ELECTRICITY_READING_REQUIRED"

    reading_off = start_agreement(
        client, token, tenant["id"], unit["id"], electricity_start_reading="100"
    )
    assert reading_off.status_code == 400
    assert reading_off.json()["error"]["code"] == "ELECTRICITY_NOT_ENABLED"

    zero_owes = start_agreement(
        client, token, tenant["id"], unit["id"], opening_direction="owes", opening_amount="0"
    )
    assert zero_owes.status_code == 400
    assert zero_owes.json()["error"]["code"] == "INVALID_OPENING_BALANCE"

    amount_no_dir = start_agreement(
        client, token, tenant["id"], unit["id"], opening_amount="100"
    )
    assert amount_no_dir.status_code == 400

    bad_date = start_agreement(client, token, tenant["id"], unit["id"], start_date_ad="14-04-2025")
    assert bad_date.status_code == 422 and bad_date.json()["error"]["code"] == "VALIDATION_ERROR"

    bad_rent = start_agreement(client, token, tenant["id"], unit["id"], monthly_rent="0")
    assert bad_rent.status_code == 422

    bad_due = start_agreement(client, token, tenant["id"], unit["id"], due_day_bs=31)
    assert bad_due.status_code == 422


def test_patch_terms_and_strict_fields(client, owner):
    token = owner["token"]
    headers = auth_headers(token)
    prop, unit, tenant = setup_one(client, token)
    agreement = start_agreement(client, token, tenant["id"], unit["id"]).json()
    path = f"/api/v1/agreements/{agreement['id']}"

    updated = client.patch(
        path,
        json={
            "due_day_bs": 7, "deposit_amount": "10000",
            "electricity_enabled": True, "electricity_start_reading": "450",
            "water_enabled": True, "water_amount": "600",
        },
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["due_day_bs"] == 7
    assert updated.json()["electricity_start_reading"] == "450.00"
    assert updated.json()["water_amount"] == "600.00"

    no_reading = client.patch(
        path, json={"electricity_start_reading": None}, headers=headers
    )
    assert no_reading.status_code == 400
    assert no_reading.json()["error"]["code"] == "ELECTRICITY_READING_REQUIRED"

    off = client.patch(path, json={"electricity_enabled": False}, headers=headers)
    assert off.status_code == 200 and off.json()["electricity_start_reading"] is None

    for forbidden in ({"monthly_rent": "10000"}, {"status": "terminated"},
                      {"tenant_id": 2}, {"created_by": 1}):
        rejected = client.patch(path, json=forbidden, headers=headers)
        assert rejected.status_code == 422, forbidden

    client.post(f"{path}/terminate", json={"end_date_ad": "2025-05-14"}, headers=headers)
    inactive = client.patch(path, json={"due_day_bs": 8}, headers=headers)
    assert inactive.status_code == 409
    assert inactive.json()["error"]["code"] == "AGREEMENT_NOT_ACTIVE"


def test_terminate_rules_and_list_filters(client, owner):
    token = owner["token"]
    headers = auth_headers(token)
    prop, unit, tenant = setup_one(client, token)
    agreement = start_agreement(client, token, tenant["id"], unit["id"]).json()
    path = f"/api/v1/agreements/{agreement['id']}"

    before = client.post(f"{path}/terminate", json={"end_date_ad": "2025-04-13"}, headers=headers)
    assert before.status_code == 400 and before.json()["error"]["code"] == "END_BEFORE_START"

    tomorrow = date.fromordinal(date.today().toordinal() + 1).isoformat()
    future = client.post(f"{path}/terminate", json={"end_date_ad": tomorrow}, headers=headers)
    assert future.status_code == 400 and future.json()["error"]["code"] == "END_IN_FUTURE"

    done = client.post(
        f"{path}/terminate", json={"end_date_ad": "2025-05-14", "reason": "Left"}, headers=headers
    )
    assert done.status_code == 200
    assert done.json()["status"] == "terminated"
    assert done.json()["end_reason"] == "Left"
    again = client.post(f"{path}/terminate", json={"end_date_ad": "2025-05-14"}, headers=headers)
    assert again.status_code == 409 and again.json()["error"]["code"] == "AGREEMENT_NOT_ACTIVE"

    assert client.get("/api/v1/agreements", headers=headers).json()["total"] == 0
    done_list = client.get("/api/v1/agreements?status=terminated", headers=headers).json()
    assert done_list["total"] == 1
    assert done_list["items"][0]["tenant_name"] == "Sita Sharma"
    assert done_list["items"][0]["property_name"] == prop["name"]
    all_list = client.get(
        f"/api/v1/agreements?status=all&tenant_id={tenant['id']}&unit_id={unit['id']}",
        headers=headers,
    ).json()
    assert all_list["total"] == 1


def test_detail_unknown_is_404(client, owner):
    response = client.get("/api/v1/agreements/999", headers=auth_headers(owner["token"]))
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "AGREEMENT_NOT_FOUND"


def test_archived_unit_and_tenant_refused(client, owner):
    token = owner["token"]
    headers = auth_headers(token)
    prop = make_property(client, token)
    unit = make_unit(client, token, prop["id"])
    tenant = make_tenant(client, token)
    client.post(f"/api/v1/units/{unit['id']}/archive", headers=headers)
    archived_unit = start_agreement(client, token, tenant["id"], unit["id"])
    assert archived_unit.status_code == 409
    assert archived_unit.json()["error"]["code"] == "UNIT_ARCHIVED"

    unit2 = make_unit(client, token, prop["id"], label="Shop 1", unit_type="shop")
    client.post(f"/api/v1/tenants/{tenant['id']}/archive", headers=headers)
    archived_tenant = start_agreement(client, token, tenant["id"], unit2["id"])
    assert archived_tenant.status_code == 409
    assert archived_tenant.json()["error"]["code"] == "TENANT_ARCHIVED"
