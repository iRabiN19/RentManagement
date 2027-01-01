import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import flet as ft

from src.labels import label
from src.services import receipts as receipt_service
from src.state import AppState
from src.views import payments_view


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
    created = []
    voided = []
    payments = []
    pdf_calls = []

    def __init__(self, base_url, token):
        pass

    def list_payments(self, include_void=True, q=""):
        return {"items": [dict(p) for p in type(self).payments], "total": len(type(self).payments)}

    def get_payment(self, payment_id):
        return next(p for p in type(self).payments if p["id"] == payment_id)

    def get_receipt_pdf(self, payment_id, lang="ne", duplicate=False):
        type(self).pdf_calls.append((payment_id, lang, duplicate))
        return b"%PDF-1.4 test receipt"

    def outstanding_dues(self):
        return {
            "items": [
                {
                    "id": 11,
                    "agreement_id": 3,
                    "month_label_en": "Baishakh 2082",
                    "balance": "9000.00",
                    "tenant_name": "Sita",
                    "unit_label": "A1",
                }
            ]
        }

    def get_today_calendar(self):
        return {"ad": "2025-04-14", "bs": {"year": 2082, "month": 1, "day": 1}}

    def create_payment(self, payload):
        type(self).created.append(payload)
        payment = _payment(1, "2082-0001", False)
        payment["allocations"][0]["amount"] = payload["allocations"][0]["amount"]
        type(self).payments.insert(0, payment)
        return payment

    def void_payment(self, payment_id, payload):
        type(self).voided.append((payment_id, payload))
        payment = next(p for p in type(self).payments if p["id"] == payment_id)
        payment["is_void"] = True
        payment["void_reason"] = payload["reason"]
        return payment

    def close(self):
        pass


def _payment(payment_id=1, receipt_no="2082-0001", voided=False):
    return {
        "id": payment_id,
        "receipt_no": receipt_no,
        "agreement_id": 3,
        "tenant_name": "Sita",
        "unit_label": "A1",
        "property_name": "Home",
        "payment_date_ad": "2025-04-14",
        "payment_date_bs": {"year": 2082, "month": 1, "day": 1},
        "total_amount": "9000.00",
        "method": "cash",
        "note": None,
        "received_by_name": "Owner",
        "is_void": voided,
        "void_reason": "wrong entry" if voided else None,
        "allocations": [
            {
                "rent_due_id": 11,
                "month_label_en": "Baishakh 2082",
                "amount": "9000.00",
            }
        ],
    }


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


def _button(control, text):
    matches = _find_all(
        control,
        lambda c: isinstance(c, (ft.Button, ft.TextButton)) and c.content == text,
    )
    return matches[0] if matches else None


def _setup(monkeypatch):
    monkeypatch.setattr(payments_view, "ApiClient", _FakeClient)
    _FakeClient.created = []
    _FakeClient.voided = []
    _FakeClient.pdf_calls = []
    _FakeClient.payments = [_payment()]
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    view = payments_view.build_payments_view(page, state)
    return page, view


def test_payments_page_lists_payment_and_shows_receipt(monkeypatch):
    page, view = _setup(monkeypatch)
    texts = _texts(view)
    assert "2082-0001" in texts
    assert "Sita" in texts
    _button(view, label("payments.view_receipt")).on_click(None)
    receipt = page.dialogs[-1]
    texts = _texts(receipt)
    assert label("payments.receipt") + " 2082-0001" in texts
    assert "Baishakh 2082: 9000.00" in texts
    assert f"{label('payments.total')}: 9000.00" in texts
    assert _button(receipt, label("payments.void")) is not None


def test_record_payment_allocates_to_due_and_opens_receipt(monkeypatch):
    page, view = _setup(monkeypatch)
    _button(view, label("payments.record")).on_click(None)
    dialog = page.dialogs[-1]
    checkbox = _find_all(dialog, lambda c: isinstance(c, ft.Checkbox))[0]
    checkbox.value = True
    checkbox.on_change(None)
    _button(dialog, label("payments.save")).on_click(None)
    assert _FakeClient.created == [
        {
            "agreement_id": 3,
            "payment_date_ad": "2025-04-14",
            "allocations": [{"rent_due_id": 11, "amount": "9000.00"}],
            "note": None,
        }
    ]
    assert page.dialogs[-1].title.value == label("payments.receipt") + " 2082-0001"
    assert _FakeClient.payments[0]["receipt_no"] == "2082-0001"


def test_receipt_dialog_saves_and_opens_pdf(monkeypatch, tmp_path):
    monkeypatch.setenv("RENTAPP_DATA_DIR", str(tmp_path))
    opened = []
    monkeypatch.setattr(
        receipt_service, "open_file", lambda path: opened.append(path) or True
    )
    page, view = _setup(monkeypatch)
    _button(view, label("payments.view_receipt")).on_click(None)
    receipt = page.dialogs[-1]
    _button(receipt, label("payments.pdf")).on_click(None)
    assert _FakeClient.pdf_calls == [(1, "ne", False)]
    saved = tmp_path / "receipts" / "2082-0001.pdf"
    assert saved.read_bytes() == b"%PDF-1.4 test receipt"
    assert opened == [saved]
    assert label("payments.pdf.saved", path=str(saved)) in _texts(receipt)


def test_receipt_pdf_shows_saved_path_when_open_fails(monkeypatch, tmp_path):
    monkeypatch.setenv("RENTAPP_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(receipt_service, "open_file", lambda path: False)
    page, view = _setup(monkeypatch)
    _button(view, label("payments.view_receipt")).on_click(None)
    receipt = page.dialogs[-1]
    _button(receipt, label("payments.pdf")).on_click(None)
    saved = tmp_path / "receipts" / "2082-0001.pdf"
    assert label("payments.pdf.open_failed", path=str(saved)) in _texts(receipt)


def test_void_payment_from_receipt_shows_void_mark(monkeypatch):
    page, view = _setup(monkeypatch)
    _button(view, label("payments.view_receipt")).on_click(None)
    receipt = page.dialogs[-1]
    _button(receipt, label("payments.void")).on_click(None)
    void_dialog = page.dialogs[-1]
    reason = _find_all(
        void_dialog,
        lambda c: isinstance(c, ft.TextField) and c.label == label("payments.void.reason"),
    )[0]
    reason.value = "wrong entry"
    _button(void_dialog, label("payments.void.save")).on_click(None)
    assert _FakeClient.voided == [(1, {"reason": "wrong entry"})]
    updated_receipt = page.dialogs[-1]
    assert any(
        text.startswith(label("payments.voided")) and "wrong entry" in text
        for text in _texts(updated_receipt)
    )
