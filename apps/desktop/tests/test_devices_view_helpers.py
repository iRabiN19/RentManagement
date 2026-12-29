import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.views.devices_view import format_last_sync, status_label


def test_format_last_sync_none():
    assert format_last_sync(None) == "Never"


def test_format_last_sync_empty():
    assert format_last_sync("") == "Never"


def test_format_last_sync_value():
    assert format_last_sync("2026-01-01T00:00:00") == "2026-01-01T00:00:00"


def test_status_label_active():
    assert status_label(False) == "Active"


def test_status_label_revoked():
    assert status_label(True) == "Revoked"
