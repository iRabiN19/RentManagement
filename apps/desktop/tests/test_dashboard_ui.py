import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import flet as ft

from src.labels import label
from src.state import AppState
from src.views import dashboard_view


class _FakePage:
    def __init__(self):
        self.dialogs = []
        self.popped = 0

    def run_thread(self, handler, *args):
        handler(*args)

    def update(self):
        return None

    def show_dialog(self, dialog):
        self.dialogs.append(dialog)

    def pop_dialog(self):
        self.popped += 1


class _FakeClient:
    def __init__(self, base_url, token):
        pass

    def get_today_calendar(self):
        return {"ad": "2025-04-14", "bs": {"year": 2082, "month": 1, "day": 1}}

    def list_properties(self, include_archived=False):
        return {"items": [{"id": 1}, {"id": 2}]}

    def list_units(self, status=None, property_id=None, include_archived=False):
        return {"items": [{"id": 10}]}

    def list_tenants(self, status="active", q=""):
        return {"items": [{"id": 1}, {"id": 2}, {"id": 3}]}

    def list_agreements(self, status="active", tenant_id=None, unit_id=None):
        return {"items": [{"id": 1}]}

    def list_dues(self, bs_year, bs_month, status=None, property_id=None, q=None):
        return {
            "items": [],
            "totals": {
                "billed": "17100.00",
                "paid": "9000.00",
                "discounts": "100.00",
                "balance": "8000.00",
            },
        }

    def outstanding_dues(self, as_of=None):
        return {
            "items": [
                {
                    "id": 11,
                    "tenant_name": "Sita",
                    "unit_label": "A1",
                    "month_label_en": "Baishakh 2082",
                    "balance": "8000.00",
                    "overdue_days": 5,
                },
                {
                    "id": 12,
                    "tenant_name": "Hari",
                    "unit_label": "B2",
                    "month_label_en": "Baishakh 2082",
                    "balance": "1000.00",
                    "overdue_days": 0,
                },
            ]
        }

    def list_payments(self, include_void=True, q=""):
        return {
            "items": [
                {
                    "id": 1,
                    "receipt_no": "2082-0001",
                    "tenant_name": "Sita",
                    "total_amount": "9000.00",
                    "payment_date_ad": "2025-04-14",
                }
            ]
        }

    def close(self):
        pass


def _find_all(control, predicate):
    found = [control] if predicate(control) else []
    for child in getattr(control, "controls", []) or []:
        found.extend(_find_all(child, predicate))
    for child in getattr(control, "actions", []) or []:
        found.extend(_find_all(child, predicate))
    for child in (getattr(control, "content", None), getattr(control, "title", None)):
        if isinstance(child, ft.Control):
            found.extend(_find_all(child, predicate))
    return found


def _texts(control):
    found = []
    if isinstance(control, ft.Text):
        found.append(control.value)
    for child in getattr(control, "controls", []) or []:
        found.extend(_texts(child))
    for child in (getattr(control, "content", None), getattr(control, "title", None)):
        if isinstance(child, ft.Control):
            found.extend(_texts(child))
    return found


def test_dashboard_shows_counts_totals_overdue_and_recent_payments(monkeypatch):
    monkeypatch.setattr(dashboard_view, "ApiClient", _FakeClient)
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    view = dashboard_view.build_dashboard_view(page, state)

    texts = _texts(view)
    assert f"{label('dashboard.properties')}: 2" in texts
    assert f"{label('dashboard.units')}: 1" in texts
    assert f"{label('dashboard.tenants')}: 3" in texts
    assert f"{label('dashboard.agreements')}: 1" in texts
    assert f"{label('dashboard.total.billed')}: 17100.00" in texts
    assert f"{label('dashboard.total.paid')}: 9000.00" in texts
    assert any("Sita" in text for text in texts)
    assert any("2082-0001" in text for text in texts)
    assert any("8000.00" in text for text in texts)


def test_dashboard_shows_empty_states(monkeypatch):
    class _EmptyClient(_FakeClient):
        def list_properties(self, include_archived=False):
            return {"items": []}

        def list_units(self, status=None, property_id=None, include_archived=False):
            return {"items": []}

        def list_tenants(self, status="active", q=""):
            return {"items": []}

        def list_agreements(self, status="active", tenant_id=None, unit_id=None):
            return {"items": []}

        def list_dues(self, bs_year, bs_month, status=None, property_id=None, q=None):
            return {"items": [], "totals": {"billed": "0.00", "paid": "0.00", "discounts": "0.00", "balance": "0.00"}}

        def outstanding_dues(self, as_of=None):
            return {"items": []}

        def list_payments(self, include_void=True, q=""):
            return {"items": []}

    monkeypatch.setattr(dashboard_view, "ApiClient", _EmptyClient)
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    view = dashboard_view.build_dashboard_view(page, state)

    texts = _texts(view)
    assert label("dashboard.no_overdue") in texts
    assert label("dashboard.no_payments") in texts