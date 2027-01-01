import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import flet as ft

from src.components.forms import money_text
from src.labels import label
from src.state import AppState
from src.views import reports_view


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

    def list_payments(self, include_void=True, q=""):
        return {
            "items": [
                {
                    "id": 1,
                    "receipt_no": "2082-0001",
                    "total_amount": "9000.00",
                    "payment_date_bs": {"year": 2082, "month": 1, "day": 1},
                    "is_void": False,
                },
                {
                    "id": 2,
                    "receipt_no": "2082-0002",
                    "total_amount": "3000.00",
                    "payment_date_bs": {"year": 2082, "month": 2, "day": 1},
                    "is_void": False,
                },
                {
                    "id": 3,
                    "receipt_no": "2082-0003",
                    "total_amount": "1000.00",
                    "payment_date_bs": {"year": 2082, "month": 1, "day": 2},
                    "is_void": True,
                },
            ]
        }

    def close(self):
        pass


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


def test_reports_groups_monthly_income(monkeypatch):
    monkeypatch.setattr(reports_view, "ApiClient", _FakeClient)
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    view = reports_view.build_reports_view(page, state)

    texts = _texts(view)
    assert any(f"Baishakh 2082: {money_text(9000)}" in text for text in texts)
    assert any(f"Jestha 2082: {money_text(3000)}" in text for text in texts)
    assert any(f"{label('reports.total_income')}: {money_text(12000)}" in text for text in texts)


def test_reports_empty_state(monkeypatch):
    class _EmptyClient(_FakeClient):
        def list_payments(self, include_void=True, q=""):
            return {"items": []}

    monkeypatch.setattr(reports_view, "ApiClient", _EmptyClient)
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    view = reports_view.build_reports_view(page, state)

    texts = _texts(view)
    assert label("reports.empty") in texts