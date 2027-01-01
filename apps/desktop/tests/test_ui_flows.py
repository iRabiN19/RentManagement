import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import flet as ft

from src.labels import label
from src.state import AppState
from src.views import (
    agreement_detail_view,
    property_detail_view,
    start_agreement_view,
    tenant_detail_view,
)


class _FakePage:
    def run_thread(self, handler, *args):
        handler(*args)

    def update(self):
        return None

    def show_dialog(self, dialog):
        self.dialog = dialog


class _FakeClient:
    def __init__(self, base_url, token):
        pass

    def get_settings(self):
        return {"default_due_day_bs": 5}

    def list_tenants(self, status):
        return {"items": [{"id": 5, "full_name": "Sita"}]}

    def list_units(self, status):
        return {"items": [{"id": 9, "label": "A1", "property_name": "Home"}]}

    def close(self):
        pass


def _find_button(control, text):
    if isinstance(control, (ft.Button, ft.TextButton)) and control.content == text:
        return control
    for child in getattr(control, "controls", []) or []:
        found = _find_button(child, text)
        if found is not None:
            return found
    content = getattr(control, "content", None)
    if isinstance(content, ft.Control):
        return _find_button(content, text)
    return None


def _build(monkeypatch, go, tenant_id=None, back_property=None):
    monkeypatch.setattr(start_agreement_view, "ApiClient", _FakeClient)
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    view = start_agreement_view.build_start_agreement_view(
        page, state, go, tenant_id=tenant_id, back_property=back_property
    )
    return view


def test_start_agreement_back_returns_to_tenant_detail(monkeypatch):
    calls = []
    view = _build(monkeypatch, lambda view, **kw: calls.append((view, kw)), tenant_id=5)
    view.controls[0].controls[0].on_click(None)
    assert calls == [("tenant_detail", {"tenant_id": 5})]


class _TenantClient:
    def __init__(self, base_url, token):
        pass

    def get_tenant(self, tenant_id):
        return {
            "id": tenant_id,
            "full_name": "Sita",
            "is_former": False,
            "current_agreement": {"agreement_id": 3},
        }

    def get_agreement(self, agreement_id):
        return {
            "id": agreement_id,
            "status": "terminated",
            "start_date_ad": "2027-01-01",
            "due_day_bs": 5,
            "monthly_rent": "9000.00",
            "deposit_amount": "0.00",
            "tenant": {"full_name": "Sita"},
            "unit": {"label": "A1"},
            "property": {"name": "Home"},
            "rent_changes": [],
        }

    def get_ledger(self, agreement_id):
        return {
            "current_rent": "9000.00",
            "opening_credit_remaining": "0.00",
            "totals": {"billed": "0.00", "paid": "0.00", "discounts": "0.00", "balance": "0.00"},
            "items": [],
        }

    def get_today_calendar(self):
        return {"bs": {"year": 2083, "month": 9}}

    def close(self):
        pass


class _PropertyClient:
    def __init__(self, base_url, token):
        pass

    def list_properties(self, include_archived=False):
        return {"items": [{"id": 7, "name": "Home", "address": "", "notes": ""}]}

    def list_property_units(self, property_id, include_archived=False):
        return {
            "items": [
                {
                    "id": 9,
                    "label": "A1",
                    "unit_type": "flat",
                    "floor": None,
                    "status": "vacant",
                    "is_archived": False,
                }
            ]
        }

    def close(self):
        pass


def test_open_from_tenant_detail_and_back_returns(monkeypatch):
    calls = []
    monkeypatch.setattr(tenant_detail_view, "ApiClient", _TenantClient)
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    view = tenant_detail_view.build_tenant_detail_view(
        page, state, lambda view, **kw: calls.append((view, kw)), 5
    )
    open_button = _find_button(view, label("tenants.view_agreement"))
    assert open_button is not None
    open_button.on_click(None)
    assert calls == [("agreement_detail", {"agreement_id": 3, "tenant_id": 5})]

    monkeypatch.setattr(agreement_detail_view, "ApiClient", _TenantClient)
    detail = agreement_detail_view.build_agreement_detail_view(
        page, state, lambda view, **kw: calls.append((view, kw)), 3, tenant_id=5
    )
    detail.controls[0].controls[0].on_click(None)
    assert calls[-1] == ("tenant_detail", {"tenant_id": 5})


def test_open_from_property_detail_and_cancel_returns(monkeypatch):
    calls = []
    monkeypatch.setattr(property_detail_view, "ApiClient", _PropertyClient)
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    view = property_detail_view.build_property_detail_view(
        page, state, lambda view, **kw: calls.append((view, kw)), 7
    )
    open_button = _find_button(view, label("units.start_agreement"))
    assert open_button is not None
    open_button.on_click(None)
    assert calls == [
        ("start_agreement", {"unit_id": 9, "tenant_id": None, "back_property": 7})
    ]

    form = _build(
        monkeypatch,
        lambda view, **kw: calls.append((view, kw)),
        back_property=calls[0][1]["back_property"],
    )
    cancel = _find_button(form, label("start.cancel"))
    assert cancel is not None
    cancel.on_click(None)
    assert calls[-1] == ("property_detail", {"property_id": 7})
