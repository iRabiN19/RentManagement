"""Tests for the mobile diagnostics labels and cards."""

import tomllib
from pathlib import Path

import flet as ft

from src.checks import (
    run_app_info,
    run_rentcore_check,
    run_scanner_probe,
    run_secure_storage_check,
    run_sqlite_check,
)
from src.labels import EN, NE, label
from src.version import APP_VERSION
from src.views.diagnostics_view import _card

STATUSES = ("ok", "failed", "info")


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
    row = card.content.content.controls[0]
    return [control.value for control in row.controls]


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


def test_version_matches_pyproject():
    pyproject = Path(__file__).resolve().parents[1] / "pyproject.toml"
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    assert data["project"]["version"] == APP_VERSION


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
