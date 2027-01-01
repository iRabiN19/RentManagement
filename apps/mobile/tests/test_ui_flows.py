import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "apps" / "mobile") not in sys.path:
    sys.path.insert(0, str(ROOT / "apps" / "mobile"))
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

import flet as ft

from src.labels import label
from src.views import login_view, pairing_view


class _FakePage:
    def run_thread(self, handler, *args):
        handler(*args)

    def update(self):
        return None


def _find_button(control, text):
    if isinstance(control, ft.Button) and control.content == text:
        return control
    for child in getattr(control, "controls", []) or []:
        found = _find_button(child, text)
        if found is not None:
            return found
    content = getattr(control, "content", None)
    if isinstance(content, ft.Control):
        return _find_button(content, text)
    return None


def test_pairing_view_pairs_and_moves_to_login(monkeypatch, tmp_path):
    fingerprint = "ab" * 32
    monkeypatch.setattr(pairing_view, "fetch_fingerprint", lambda host, port: fingerprint)
    monkeypatch.setattr(
        pairing_view,
        "claim_device",
        lambda host, port, code, expected_fingerprint=None: {
            "device_id": 1,
            "device_token": "device-token-1",
        },
    )
    page = _FakePage()
    state = {
        "lang": "en",
        "data_dir": str(tmp_path),
        "view": "pair",
        "pair_expected_fingerprint": fingerprint,
    }
    shown = []
    view = pairing_view.build_pairing_view(page, state, lambda: shown.append(True))
    host_field, port_field, code_field = view.controls[2:5]
    host_field.value = "127.0.0.1"
    port_field.value = "8443"
    code_field.value = "123456"
    pair_button = _find_button(view, label("en", "pair.submit"))
    assert pair_button is not None
    pair_button.on_click(None)
    assert state["view"] == "login"
    assert state["notice"] == label("en", "pair.success")
    assert shown == [True]
    assert (tmp_path / "device_token").read_text(encoding="utf-8") == "device-token-1"


def test_login_view_signs_in_and_shows_name(monkeypatch, tmp_path):
    monkeypatch.setattr(
        login_view,
        "login_phone",
        lambda data_dir, username, password: {
            "token": "session-1",
            "user": {"display_name": "Owner"},
        },
    )
    page = _FakePage()
    state = {"lang": "en", "data_dir": str(tmp_path), "view": "login"}
    view = login_view.build_login_view(page, state, lambda: None)
    username_field, password_field = view.controls[2].content.controls[1:3]
    username_field.value = "demo"
    password_field.value = "secret-pass"
    login_button = _find_button(view, label("en", "login.submit"))
    assert login_button is not None
    login_button.on_click(None)
    assert state["session_token"] == "session-1"
    assert state["user"]["display_name"] == "Owner"
    assert not login_button.disabled
