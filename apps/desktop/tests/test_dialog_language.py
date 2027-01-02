import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import flet as ft

from src.components.forms import confirm_dialog
from src.components.localized import refresh_open_dialog_labels
from src.labels import label, set_language
from src.state import AppState
from src.views import devices_view, dues_dialogs


class _FakePage:
    def __init__(self):
        self.dialogs = []

    def run_task(self, handler):
        return None

    def show_dialog(self, dialog):
        dialog.open = True
        self.dialogs.append(dialog)

    def pop_dialog(self):
        if self.dialogs:
            self.dialogs[-1].open = False

    def update(self):
        return None


def _walk(control):
    yield control
    for child in getattr(control, "controls", None) or []:
        yield from _walk(child)
    for child in getattr(control, "actions", None) or []:
        yield from _walk(child)
    for attr in ("content", "title"):
        child = getattr(control, attr, None)
        if isinstance(child, ft.Control):
            yield from _walk(child)


def _field(dialog, text):
    return next(
        c for c in _walk(dialog)
        if isinstance(c, ft.TextField) and c.label == text
    )


def test_confirm_dialog_labels_change_with_language():
    set_language("ne")
    page = _FakePage()
    dialog = confirm_dialog(
        page,
        "properties.archive.title",
        "properties.archive.body",
        "properties.archive_yes",
        "properties.cancel",
        lambda: None,
    )
    page.show_dialog(dialog)
    assert dialog.title.value == label("properties.archive.title", lang="ne")

    set_language("en")
    refresh_open_dialog_labels(page)

    assert dialog.title.value == label("properties.archive.title", lang="en")
    assert dialog.content.value == label("properties.archive.body", lang="en")
    assert dialog.actions[0].content == label("properties.cancel", lang="en")
    assert dialog.actions[1].content == label("properties.archive_yes", lang="en")


def test_connect_dialog_labels_change_with_language():
    set_language("ne")
    page = _FakePage()
    dialog = devices_view.build_connect_dialog(
        page,
        code="123456",
        address="192.168.1.23:8443",
        fingerprint="ABCD EF01",
        expires_at="2099-01-01T00:00:00",
    )
    page.show_dialog(dialog)
    assert dialog.title.value == label("devices.connect.title", lang="ne")

    set_language("en")
    refresh_open_dialog_labels(page)

    assert dialog.title.value == label("devices.connect.title", lang="en")
    texts = [c.value for c in _walk(dialog) if isinstance(c, ft.Text)]
    assert label("devices.connect.instruction", lang="en") in texts
    assert label("devices.connect.address", address="192.168.1.23:8443", lang="en") in texts
    assert label("devices.connect.fingerprint", fingerprint="ABCD EF01", lang="en") in texts
    assert dialog.actions[0].content == label("devices.connect.close", lang="en")
    assert "123456" in texts


def test_reading_dialog_labels_change_and_keep_input():
    set_language("ne")
    page = _FakePage()
    state = AppState(base_url="http://example", token="token")
    dues_dialogs.open_reading_dialog(
        page,
        state,
        "dues.reading.title_enter",
        agreement_id=1,
        year=2082,
        month=8,
        previous="1200.00",
        rate="10.00",
        on_done=lambda: None,
    )
    dialog = page.dialogs[-1]
    new_field = _field(dialog, label("dues.reading.new", lang="ne"))
    new_field.value = "1450.00"

    set_language("en")
    refresh_open_dialog_labels(page)

    assert dialog.title.value == label("dues.reading.title_enter", lang="en")
    assert new_field.label == label("dues.reading.new", lang="en")
    assert new_field.value == "1450.00"
    assert dialog.actions[0].content == label("properties.cancel", lang="en")
    assert dialog.actions[1].content == label("dues.reading.save", lang="en")
