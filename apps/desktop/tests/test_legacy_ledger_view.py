import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import flet as ft

from src.labels import label
from src.state import AppState
from src.views import legacy_ledger_view


class _FakePage:
    def run_thread(self, handler, *args):
        handler(*args)

    def update(self):
        return None


class _FakeClient:
    rows = []
    updates = []

    def __init__(self, base_url, token):
        pass

    def list_legacy_ledger(self, status=None, page=None, q=None):
        items = [dict(row) for row in type(self).rows]
        return {
            "items": items,
            "total": len(items),
            "summary": {
                "total": len(items),
                "confirmed": sum(1 for row in items if row["confirmed"]),
                "unconfirmed": sum(1 for row in items if not row["confirmed"]),
            },
            "pages": [1],
        }

    def update_legacy_ledger(self, row_id, payload):
        type(self).updates.append((row_id, payload))
        for row in type(self).rows:
            if row["id"] == row_id:
                row.update(payload)
                row["confirmed"] = bool(row.get("verified_date_bs") and row.get("verified_rent"))
                row["verified_by"] = "Owner"
                return row
        raise AssertionError("unknown row")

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
    return [c.value for c in _find_all(control, lambda c: isinstance(c, ft.Text))]


def test_legacy_screen_shows_raw_and_verified_values_and_saves(monkeypatch):
    _FakeClient.updates = []
    _FakeClient.rows = [
        {
            "id": 1,
            "source_page": 1,
            "source_row": 1,
            "tenant_label_raw": "सुजु",
            "date_raw": "2082/02/22",
            "rent_raw": "6,000?",
            "unit_reading_raw": "2003.3?",
            "batti_raw": "780?",
            "fohor_raw": "90?",
            "final_column_raw": None,
            "notes": "Several digits unclear",
            "verified_date_bs": None,
            "verified_rent": None,
            "verified_unit_reading": None,
            "verified_batti": None,
            "verified_fohor": None,
            "verified_by": None,
            "verified_at": None,
            "confirmed": False,
        },
        {
            "id": 2,
            "source_page": 1,
            "source_row": 2,
            "tenant_label_raw": "सुजु",
            "date_raw": "2082/03/24",
            "rent_raw": "6,000?",
            "unit_reading_raw": "2059?",
            "batti_raw": "950?",
            "fohor_raw": "90?",
            "final_column_raw": None,
            "notes": None,
            "verified_date_bs": "2082/03/24",
            "verified_rent": "6000",
            "verified_unit_reading": None,
            "verified_batti": None,
            "verified_fohor": None,
            "verified_by": "Owner",
            "verified_at": "2027-01-01T10:00:00",
            "confirmed": True,
        },
    ]
    monkeypatch.setattr(legacy_ledger_view, "ApiClient", _FakeClient)
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    view = legacy_ledger_view.build_legacy_ledger_view(page, state)

    texts = _texts(view)
    assert label("legacy.summary", total=2, confirmed=1, unconfirmed=1) in texts
    assert f"{label('legacy.field.date')}: 2082/02/22" in texts
    assert f"{label('legacy.field.rent')}: 6,000?" in texts
    assert label("legacy.unconfirmed") in texts
    assert label("legacy.confirmed") in texts

    fields = [
        c
        for c in _find_all(view, lambda c: isinstance(c, ft.TextField))
        if c.label != label("legacy.search")
    ]
    assert fields[0].label == label("legacy.field.date")
    fields[0].value = "2082/02/22"
    fields[1].value = "6000"
    save_buttons = _find_all(
        view,
        lambda c: isinstance(c, ft.Button) and c.content == label("legacy.save"),
    )
    save_buttons[0].on_click(None)

    assert _FakeClient.updates[0][0] == 1
    payload = _FakeClient.updates[0][1]
    assert payload["verified_date_bs"] == "2082/02/22"
    assert payload["verified_rent"] == "6000"
    assert payload["verified_unit_reading"] is None
    texts = _texts(view)
    assert label("legacy.summary", total=2, confirmed=2, unconfirmed=0) in texts
