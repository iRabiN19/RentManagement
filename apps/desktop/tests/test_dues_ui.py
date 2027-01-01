import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import flet as ft

from src.api_client import ApiError
from src.components.forms import money_text
from src.labels import error_message, label
from src.state import AppState
from src.views import dues_dialogs, dues_view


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


def _find(control, predicate):
    if predicate(control):
        return control
    for child in getattr(control, "controls", []) or []:
        found = _find(child, predicate)
        if found is not None:
            return found
    for child in getattr(control, "actions", []) or []:
        found = _find(child, predicate)
        if found is not None:
            return found
    for child in (getattr(control, "content", None), getattr(control, "title", None)):
        if isinstance(child, ft.Control):
            found = _find(child, predicate)
            if found is not None:
                return found
    return None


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


def _button(control, text):
    return _find(
        control,
        lambda c: isinstance(c, (ft.Button, ft.TextButton)) and c.content == text,
    )


def _field(control, text):
    return _find(control, lambda c: isinstance(c, ft.TextField) and c.label == text)


def _dropdown(control, text):
    return _find(control, lambda c: isinstance(c, ft.Dropdown) and c.label == text)


def _buttons(control, text):
    return _find_all(
        control,
        lambda c: isinstance(c, (ft.Button, ft.TextButton)) and c.content == text,
    )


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


class _PageClient:
    list_calls = []

    def __init__(self, base_url, token):
        pass

    def get_today_calendar(self):
        return {"ad": "2025-04-14", "bs": {"year": 2082, "month": 1, "day": 1}}

    def list_properties(self, include_archived=False):
        return {"items": [{"id": 7, "name": "Home"}]}

    def get_settings(self):
        return {"electricity_rate_per_unit": "15"}

    def list_dues(self, year, month, status=None, property_id=None, q=None):
        type(self).list_calls.append((year, month, status, property_id, q))
        return {
            "items": [
                {
                    "id": 11,
                    "agreement_id": 3,
                    "bs_year": 2082,
                    "bs_month": 1,
                    "tenant_name": "Sita",
                    "unit_label": "A1",
                    "rent_amount": "9000.00",
                    "electricity_amount": "0.00",
                    "water_amount": "500.00",
                    "waste_amount": "300.00",
                    "discounts_total": "0.00",
                    "paid_total": "0.00",
                    "balance": "9800.00",
                    "status": "unpaid",
                    "overdue_days": 0,
                    "reading_pending": True,
                    "meter_reading_id": None,
                },
                {
                    "id": 12,
                    "agreement_id": 4,
                    "bs_year": 2082,
                    "bs_month": 1,
                    "tenant_name": "Hari",
                    "unit_label": "B2",
                    "rent_amount": "7000.00",
                    "electricity_amount": "300.00",
                    "water_amount": "0.00",
                    "waste_amount": "0.00",
                    "discounts_total": "0.00",
                    "paid_total": "0.00",
                    "balance": "7300.00",
                    "status": "unpaid",
                    "overdue_days": 0,
                    "reading_pending": False,
                    "meter_reading_id": 9,
                },
            ],
            "total": 2,
            "totals": {
                "billed": "17100.00",
                "paid": "0.00",
                "discounts": "0.00",
                "balance": "17100.00",
            },
        }

    def get_agreement(self, agreement_id):
        return {"id": agreement_id, "electricity_start_reading": "1000.00"}

    def list_readings(self, agreement_id):
        return {"items": []}

    def get_due(self, due_id):
        detail = {
            "id": due_id,
            "month_label_en": "Baishakh 2082",
            "due_date_ad": "2025-04-18",
            "due_date_bs": {"year": 2082, "month": 1, "day": 5},
            "rent_amount": "9000.00",
            "electricity_amount": "750.00",
            "water_amount": "500.00",
            "waste_amount": "300.00",
            "opening_applied": "0.00",
            "discounts_total": "1000.00",
            "paid_total": "0.00",
            "balance": "9550.00",
            "status": "partly_paid",
            "overdue_days": 0,
            "reading_pending": False,
            "discounts": [
                {
                    "id": 4,
                    "amount": "1000.00",
                    "reason": "water leak",
                    "is_void": False,
                    "void_reason": None,
                }
            ],
            "allocations": [
                {
                    "payment_id": 1,
                    "receipt_no": "2082-0001",
                    "payment_date_ad": "2025-04-14",
                    "amount": "4000.00",
                    "is_void": False,
                },
                {
                    "payment_id": 2,
                    "receipt_no": "2082-0002",
                    "payment_date_ad": "2025-04-15",
                    "amount": "1000.00",
                    "is_void": True,
                },
            ] if due_id == 11 else [],
        }
        if due_id == 12:
            detail["reading"] = {
                "id": 9,
                "previous_reading": "1200.00",
                "rate_per_unit": "15.00",
            }
        return detail

    def close(self):
        pass


class _DialogClient:
    calls = []

    def __init__(self, base_url, token):
        pass

    def create_reading(self, payload):
        type(self).calls.append(("create_reading", payload))

    def correct_reading(self, reading_id, payload):
        type(self).calls.append(("correct_reading", reading_id, payload))

    def add_discount(self, due_id, payload):
        type(self).calls.append(("add_discount", due_id, payload))

    def void_discount(self, discount_id, payload):
        type(self).calls.append(("void_discount", discount_id, payload))

    def create_rent_change(self, agreement_id, payload):
        type(self).calls.append(("create_rent_change", agreement_id, payload))

    def close(self):
        pass


def test_dues_page_renders_rows_totals_and_ledger_action(monkeypatch):
    monkeypatch.setattr(dues_view, "ApiClient", _PageClient)
    page = _FakePage()
    calls = []
    state = AppState(base_url="http://example", token="token")
    view = dues_view.build_dues_view(page, state, lambda view, **kw: calls.append((view, kw)))
    texts = _texts(view)
    assert "Sita" in texts
    assert "9800.00" in texts
    assert label("dues.status.unpaid") in texts
    assert _button(view, label("dues.correct_reading")).disabled is True
    ledger_button = _button(view, label("dues.open_ledger"))
    assert ledger_button is not None
    ledger_button.on_click(None)
    assert calls == [("agreement_detail", {"agreement_id": 3})]


def test_due_detail_dialog_shows_breakdown_and_history(monkeypatch):
    monkeypatch.setattr(dues_view, "ApiClient", _PageClient)
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    dues_view._due_detail_dialog(page, state, 11, lambda: None)
    assert len(page.dialogs) == 1
    dialog = page.dialogs[0]
    texts = _texts(dialog)
    assert any("Baishakh 2082" in text for text in texts)
    assert any("water leak" in text for text in texts)
    assert label("dues.detail.allocations") in texts
    assert "2082-0001 — 2025-04-14 — 4000.00" in texts
    assert f"2082-0002 — 2025-04-15 — 1000.00 ({label('dues.detail.voided')})" in texts


def test_due_detail_dialog_shows_no_payment_message(monkeypatch):
    monkeypatch.setattr(dues_view, "ApiClient", _PageClient)
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    dues_view._due_detail_dialog(page, state, 12, lambda: None)
    assert label("dues.detail.no_payments") in _texts(page.dialogs[0])


def test_dues_page_filters_and_year_error(monkeypatch):
    monkeypatch.setattr(dues_view, "ApiClient", _PageClient)
    _PageClient.list_calls = []
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    view = dues_view.build_dues_view(page, state, lambda view, **kw: None)
    assert _PageClient.list_calls == [(2082, 1, None, None, None)]
    _field(view, label("dues.year")).value = "2082"
    _dropdown(view, label("dues.month")).value = "2"
    _dropdown(view, label("dues.status")).value = "overdue"
    _dropdown(view, label("dues.property")).value = "7"
    _field(view, label("dues.search")).value = "Sita"
    _button(view, label("dues.apply")).on_click(None)
    assert _PageClient.list_calls[-1] == (2082, 2, "overdue", 7, "Sita")
    calls = len(_PageClient.list_calls)
    _field(view, label("dues.year")).value = "abc"
    _button(view, label("dues.apply")).on_click(None)
    assert label("dues.year_error") in _texts(view)
    assert len(_PageClient.list_calls) == calls
    _field(view, label("dues.year")).value = "2082"
    _button(view, label("dues.apply")).on_click(None)
    assert label("dues.year_error") not in _texts(view)


def test_enter_reading_dialog_posts_new_reading(monkeypatch):
    monkeypatch.setattr(dues_dialogs, "ApiClient", _DialogClient)
    _DialogClient.calls = []
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    done = []
    dues_dialogs.open_reading_dialog(
        page, state, "dues.reading.title_enter", 3, 2082, 1, "1200.00", "15.00", lambda: done.append(True)
    )
    dialog = page.dialogs[0]
    new_field = _field(dialog, label("dues.reading.new"))
    new_field.value = "1250"
    _button(dialog, label("dues.reading.save")).on_click(None)
    assert _DialogClient.calls == [
        ("create_reading", {"agreement_id": 3, "bs_year": 2082, "bs_month": 1, "new_reading": "1250"})
    ]
    assert page.popped == 1
    assert done == [True]


def test_reading_dialog_rejects_blank_and_previews_only_numbers(monkeypatch):
    monkeypatch.setattr(dues_dialogs, "ApiClient", _DialogClient)
    _DialogClient.calls = []
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    dues_dialogs.open_reading_dialog(
        page,
        state,
        "dues.reading.title_correct",
        3,
        2082,
        1,
        "1200.00",
        "15.00",
        lambda: None,
        reading_id=9,
    )
    dialog = page.dialogs[0]
    new_field = _field(dialog, label("dues.reading.new"))
    new_field.value = ""
    new_field.on_change(None)
    assert all("−" not in text and "-" not in text for text in _texts(dialog))
    _field(dialog, label("dues.reading.reason")).value = "misread"
    _button(dialog, label("dues.reading.save")).on_click(None)
    assert _DialogClient.calls == []
    assert label("start.number_error") in _texts(dialog)
    new_field.value = "1260"
    new_field.on_change(None)
    _button(dialog, label("dues.reading.save")).on_click(None)
    assert _DialogClient.calls == [
        ("correct_reading", 9, {"new_reading": "1260", "reason": "misread"})
    ]


def test_correct_reading_dialog_requires_reason_and_posts(monkeypatch):
    monkeypatch.setattr(dues_dialogs, "ApiClient", _DialogClient)
    _DialogClient.calls = []
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    done = []
    dues_dialogs.open_reading_dialog(
        page,
        state,
        "dues.reading.title_correct",
        3,
        2082,
        1,
        "1200.00",
        "15.00",
        lambda: done.append(True),
        reading_id=9,
    )
    dialog = page.dialogs[0]
    _field(dialog, label("dues.reading.new")).value = "1260"
    reason = _field(dialog, label("dues.reading.reason"))
    reason.value = ""
    _button(dialog, label("dues.reading.save")).on_click(None)
    assert _DialogClient.calls == []
    assert page.popped == 0
    reason.value = "misread"
    _button(dialog, label("dues.reading.save")).on_click(None)
    assert _DialogClient.calls == [
        ("correct_reading", 9, {"new_reading": "1260", "reason": "misread"})
    ]
    assert page.popped == 1
    assert done == [True]


def test_discount_and_void_dialogs_post(monkeypatch):
    monkeypatch.setattr(dues_dialogs, "ApiClient", _DialogClient)
    _DialogClient.calls = []
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    done = []
    due = {"id": 11, "balance": "9000.00"}
    dues_dialogs.open_discount_dialog(page, state, due, lambda: done.append(True))
    dialog = page.dialogs[0]
    balance_line = label("dues.discount.balance", balance=money_text("9000.00"))
    assert balance_line in _texts(dialog)
    _button(dialog, label("dues.discount.save")).on_click(None)
    assert label("start.number_error") in _texts(dialog)
    assert balance_line in _texts(dialog)
    _field(dialog, label("dues.discount.amount")).value = "500"
    _field(dialog, label("dues.discount.reason")).value = "leak"
    _button(dialog, label("dues.discount.save")).on_click(None)
    assert _DialogClient.calls == [("add_discount", 11, {"amount": "500", "reason": "leak"})]
    assert page.popped == 1
    assert done == [True]

    page2 = _FakePage()
    dues_dialogs.open_void_discount_dialog(
        page2, state, {"id": 4, "amount": "1000.00", "reason": "water leak"}, lambda: done.append(True)
    )
    dialog2 = page2.dialogs[0]
    assert any("water leak" in text for text in _texts(dialog2))
    _field(dialog2, label("dues.discount.void_reason")).value = "wrong tenant"
    _button(dialog2, label("dues.discount.void_save")).on_click(None)
    assert _DialogClient.calls[-1] == ("void_discount", 4, {"reason": "wrong tenant"})
    assert page2.popped == 1


def test_rent_change_dialog_posts(monkeypatch):
    monkeypatch.setattr(dues_dialogs, "ApiClient", _DialogClient)
    _DialogClient.calls = []
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    done = []
    dues_dialogs.open_rent_change_dialog(
        page, state, 3, 2082, lambda: done.append(True), month=9
    )
    dialog = page.dialogs[0]
    year_dropdown = _dropdown(dialog, label("dues.rent_change.year"))
    assert "2083" in [option.key for option in year_dropdown.options]
    year_dropdown.value = "2083"
    month_dropdown = _dropdown(dialog, label("dues.rent_change.years"))
    assert month_dropdown.value == "9"
    month_dropdown.value = "2"
    _field(dialog, label("dues.rent_change.new_rent")).value = "9500"
    _field(dialog, label("dues.rent_change.reason")).value = "annual"
    _button(dialog, label("dues.rent_change.save")).on_click(None)
    assert _DialogClient.calls == [
        (
            "create_rent_change",
            3,
            {
                "effective_bs_year": 2083,
                "effective_bs_month": 2,
                "new_rent": "9500",
                "reason": "annual",
            },
        )
    ]
    assert page.popped == 1
    assert done == [True]


def test_dues_page_row_buttons_open_reading_and_discount_dialogs(monkeypatch):
    monkeypatch.setattr(dues_view, "ApiClient", _PageClient)
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    view = dues_view.build_dues_view(page, state, lambda view, **kw: None)

    _buttons(view, label("dues.enter_reading"))[0].on_click(None)
    assert page.dialogs[-1].title.value == label("dues.reading.title_enter")

    _buttons(view, label("dues.correct_reading"))[1].on_click(None)
    correct_dialog = page.dialogs[-1]
    assert correct_dialog.title.value == label("dues.reading.title_correct")
    assert _field(correct_dialog, label("dues.reading.previous")).value == "1200.00"

    _buttons(view, label("dues.add_discount"))[0].on_click(None)
    assert page.dialogs[-1].title.value == label("dues.discount.title")


class _ErrorDialogClient(_DialogClient):
    def create_reading(self, payload):
        raise ApiError(409, "READING_EXISTS", {}, "A reading already exists for this month")


def test_reading_dialog_shows_save_error_and_stays_open(monkeypatch):
    monkeypatch.setattr(dues_dialogs, "ApiClient", _ErrorDialogClient)
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    done = []
    dues_dialogs.open_reading_dialog(
        page, state, "dues.reading.title_enter", 3, 2082, 1, "1200.00", "15.00", lambda: done.append(True)
    )
    dialog = page.dialogs[0]
    _field(dialog, label("dues.reading.new")).value = "1250"
    save = _button(dialog, label("dues.reading.save"))
    save.on_click(None)
    assert page.popped == 0
    assert done == []
    assert not save.disabled
    assert save.content == label("dues.reading.save")
    assert error_message("READING_EXISTS") in _texts(dialog)
