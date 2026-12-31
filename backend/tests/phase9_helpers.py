"""Shared helpers for Phase 9 API tests."""

from conftest import auth_headers


def make_property(client, token, name="Ghar 1", **extra):
    response = client.post(
        "/api/v1/properties", json={"name": name, **extra}, headers=auth_headers(token)
    )
    assert response.status_code == 201, response.text
    return response.json()


def make_unit(client, token, property_id, label="Flat 2B", unit_type="flat", **extra):
    response = client.post(
        f"/api/v1/properties/{property_id}/units",
        json={"label": label, "unit_type": unit_type, **extra},
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return response.json()


def make_tenant(client, token, full_name="Sita Sharma", **extra):
    response = client.post(
        "/api/v1/tenants", json={"full_name": full_name, **extra}, headers=auth_headers(token)
    )
    assert response.status_code == 201, response.text
    return response.json()


def start_agreement(client, token, tenant_id, unit_id, **overrides):
    payload = {
        "tenant_id": tenant_id,
        "unit_id": unit_id,
        "start_date_ad": "2025-04-14",
        "monthly_rent": "9000",
        "due_day_bs": 5,
        "deposit_amount": "9000",
    }
    payload.update(overrides)
    return client.post("/api/v1/agreements", json=payload, headers=auth_headers(token))


def setup_one(client, token):
    prop = make_property(client, token)
    unit = make_unit(client, token, prop["id"])
    tenant = make_tenant(client, token)
    return prop, unit, tenant
