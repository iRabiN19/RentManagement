"""Tests for the mobile diagnostics labels and cards."""

import asyncio
import tomllib
from pathlib import Path

import flet as ft

from src import app as app_module
from src import local_db
from src.app import main
from src.checks import (
    run_app_info,
    run_rentcore_check,
    run_scanner_probe,
    run_secure_storage_check,
    run_sqlite_check,
)
from src.labels import EN, NE, label
from src.storage import db_path, read_language, write_language
from src.version import APP_VERSION
from src.views.diagnostics_view import _card
from src.views.welcome_view import build_welcome_view

STATUSES = ("ok", "failed", "info")
MOBILE = Path(__file__).resolve().parents[1]
FONT_FILE = MOBILE / "assets" / "fonts" / "NotoSansDevanagari-Regular.ttf"
OFL_FILE = MOBILE / "assets" / "fonts" / "OFL.txt"


class _FakePage:
    def __init__(self):
        self.fonts = None
        self.theme = None
        self.title = None
        self.controls = []
        self.tasks = []

    def add(self, *controls):
        self.controls.extend(controls)

    def update(self):
        pass

    def run_task(self, handler):
        self.tasks.append(handler())


def _run_tasks(page):
    for coro in page.tasks:
        asyncio.run(coro)
    page.tasks.clear()


def _all_results(tmp_path):
    data_dir = str(tmp_path)
    return [
        run_app_info(APP_VERSION, data_dir),
        run_sqlite_check(data_dir),
        run_secure_storage_check(data_dir),
        run_rentcore_check(),
        run_scanner_probe(),
    ]


def _texts(card):
    row = card.content.controls[0]
    return [control.value for control in row.controls]


def _root_view(page):
    """Unwrap SafeArea -> gradient container -> view."""
    safe_area = page.controls[0]
    assert isinstance(safe_area, ft.SafeArea)
    return safe_area.content.content


def _find_switch(control):
    if isinstance(control, ft.Switch):
        return control
    for child in getattr(control, "controls", None) or []:
        found = _find_switch(child)
        if found:
            return found
    content = getattr(control, "content", None)
    return _find_switch(content) if content is not None else None


def test_check_results_have_title_key_and_status_label(tmp_path):
    for result in _all_results(tmp_path):
        key = result["key"]
        status = result["status"]
        assert status in STATUSES
        for table in (EN, NE):
            assert table.get(key), key
            assert table.get(f"status.{status}"), f"status.{status}"


def test_diagnostics_smoke_on_pc(tmp_path):
    results = _all_results(tmp_path)
    by_key = {result["key"]: result for result in results}
    assert by_key["check.app"]["status"] == "ok"
    assert "commit=" in by_key["check.app"]["detail"]
    assert by_key["check.sqlite"]["status"] == "ok"
    assert by_key["check.secure"]["status"] == "ok"
    assert by_key["check.rentcore"]["status"] == "ok"
    assert by_key["check.scanner"]["status"] == "info"
    for result in results:
        assert result["detail"]


def test_sqlite_check_deletes_old_diag_rows_after_counting(tmp_path):
    data_dir = str(tmp_path)
    path = db_path(data_dir)
    conn = local_db.connect(path)
    local_db.ensure_schema(conn)
    local_db.set_meta(conn, "diag_old1", "x")
    local_db.set_meta(conn, "diag_old2", "x")
    conn.close()

    result = run_sqlite_check(data_dir)

    assert result["status"] == "ok"
    assert "diag rows: 3" in result["detail"]
    conn = local_db.connect(path)
    keys = [
        row[0]
        for row in conn.execute(
            "SELECT key FROM meta WHERE key LIKE 'diag_%'"
        ).fetchall()
    ]
    conn.close()
    assert len(keys) == 1
    assert keys[0] not in ("diag_old1", "diag_old2")


def test_version_matches_pyproject():
    pyproject = Path(__file__).resolve().parents[1] / "pyproject.toml"
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    assert data["project"]["version"] == APP_VERSION


def test_bundled_font_and_license_exist():
    assert FONT_FILE.is_file()
    assert FONT_FILE.stat().st_size > 10000
    assert FONT_FILE.read_bytes()[:4] in (b"\x00\x01\x00\x00", b"OTTO")
    assert OFL_FILE.is_file()
    assert "SIL Open Font License" in OFL_FILE.read_text(encoding="utf-8")


def test_app_registers_bundled_font():
    page = _FakePage()
    main(page)
    assert page.fonts == {"NotoSansDevanagari": "fonts/NotoSansDevanagari-Regular.ttf"}
    assert (MOBILE / "assets" / page.fonts["NotoSansDevanagari"]).is_file()
    assert page.theme.font_family == "NotoSansDevanagari"
    for task in page.tasks:
        task.close()


def test_root_wraps_view_in_safe_area():
    page = _FakePage()
    main(page)
    safe_area = page.controls[0]
    assert isinstance(safe_area, ft.SafeArea)
    assert safe_area.content.gradient is not None
    for task in page.tasks:
        task.close()


def test_startup_shows_skeleton_then_welcome(monkeypatch):
    async def _no_data_dir():
        return str(MOBILE)

    monkeypatch.setattr(app_module, "get_data_dir", _no_data_dir)
    monkeypatch.setattr(app_module, "BOOT_HOLD_SECONDS", 0)
    page = _FakePage()
    main(page)
    assert _root_view(page).key == "skeleton_view"
    _run_tasks(page)
    assert _root_view(page).key != "skeleton_view"
    assert page.title == "घरभाडा"


def test_language_defaults_to_nepali_and_round_trips(tmp_path):
    data_dir = str(tmp_path)
    assert read_language(data_dir) == "ne"
    write_language(data_dir, "en")
    assert read_language(data_dir) == "en"
    write_language(data_dir, "fr")
    assert read_language(data_dir) == "en"


def test_language_toggle_saves_choice(tmp_path):
    state = {"lang": "ne", "view": "welcome", "data_dir": str(tmp_path)}
    view = build_welcome_view(_FakePage(), state, lambda: None)
    switch = _find_switch(view)
    switch.on_change(None)
    assert state["lang"] == "en"
    assert read_language(str(tmp_path)) == "en"


def test_startup_loads_saved_language(monkeypatch, tmp_path):
    data_dir = str(tmp_path)
    write_language(data_dir, "en")

    async def _data_dir():
        return data_dir

    monkeypatch.setattr(app_module, "get_data_dir", _data_dir)
    monkeypatch.setattr(app_module, "BOOT_HOLD_SECONDS", 0)
    page = _FakePage()
    main(page)
    _run_tasks(page)
    assert page.title == "GharBhada"


def test_app_icon_and_splash_assets_exist():
    for name in ("icon.png", "splash.png"):
        path = MOBILE / "assets" / name
        assert path.is_file(), name
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", name


def test_font_card_keys_exist_in_both_languages():
    for key in ("check.font", "diag.font_instruction"):
        assert EN.get(key)
        assert NE.get(key)


def test_cards_render_localized_titles_and_statuses(tmp_path):
    results = _all_results(tmp_path)
    for lang in ("en", "ne"):
        for result in results:
            card = _card(lang, result["key"], result["status"], ft.Text(result["detail"]))
            title, status = _texts(card)
            assert title == label(lang, result["key"])
            assert status == label(lang, f"status.{result['status']}")
        for status in STATUSES:
            card = _card(lang, "check.font", status)
            title, status_text = _texts(card)
            assert title == label(lang, "check.font")
            assert status_text == label(lang, f"status.{status}")
