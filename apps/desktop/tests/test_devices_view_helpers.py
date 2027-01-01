import asyncio
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.labels import label
from src.views.devices_view import (
    build_connect_dialog,
    countdown_label,
    format_countdown,
    format_fingerprint,
    format_last_sync,
    seconds_left,
    status_label,
)

FP = "ab" * 32


class _FakePage:
    def __init__(self):
        self.tasks = []
        self.updates = 0
        self.popped = 0

    def run_task(self, handler):
        self.tasks.append(handler())

    def update(self):
        self.updates += 1

    def pop_dialog(self):
        self.popped += 1


def test_format_last_sync_none():
    assert format_last_sync(None) == label("devices.last_sync.never")


def test_format_last_sync_empty():
    assert format_last_sync("") == label("devices.last_sync.never")


def test_format_last_sync_value():
    assert format_last_sync("2026-01-01T00:00:00") == "2026-01-01T00:00:00"


def test_status_label_active():
    assert status_label(False) == label("devices.status.active")


def test_status_label_revoked():
    assert status_label(True) == label("devices.status.revoked")


def test_seconds_left_counts_down_and_stops_at_zero():
    now = datetime(2026, 12, 31, 12, 0, 0)
    expires = (now + timedelta(seconds=300)).isoformat()
    assert seconds_left(expires, now) == 300
    assert seconds_left(expires, now + timedelta(seconds=299.2)) == 1
    assert seconds_left(expires, now + timedelta(seconds=400)) == 0


def test_format_countdown_minutes_and_seconds():
    assert format_countdown(300) == "5:00"
    assert format_countdown(59) == "0:59"


def test_countdown_label_shows_time_then_expired():
    now = datetime(2026, 12, 31, 12, 0, 0)
    expires = (now + timedelta(seconds=125)).isoformat()
    assert countdown_label(expires, now) == label("devices.connect.countdown", time="2:05")
    assert countdown_label(expires, now + timedelta(minutes=3)) == label("devices.connect.expired")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def test_format_fingerprint_groups_in_fours():
    assert format_fingerprint("abcd1234") == "ABCD 1234"


def test_connect_dialog_shows_code_address_fingerprint_and_countdown():
    page = _FakePage()
    expires = (_utcnow() + timedelta(minutes=5)).isoformat()
    fingerprint = format_fingerprint(FP)
    dialog = build_connect_dialog(page, "123456", "192.168.1.23:8443", fingerprint, expires)
    dialog.open = True
    controls = dialog.content.controls
    assert controls[1].value == "123456"
    assert controls[2].value == label("devices.connect.address", address="192.168.1.23:8443")
    assert controls[3].value == label("devices.connect.fingerprint", fingerprint=fingerprint)
    assert controls[4].value in (
        label("devices.connect.countdown", time="5:00"),
        label("devices.connect.countdown", time="4:59"),
    )
    assert dialog.actions[0].content == label("devices.connect.close")
    for task in page.tasks:
        task.close()


def test_connect_dialog_close_button_closes_dialog():
    page = _FakePage()
    expires = (_utcnow() + timedelta(minutes=5)).isoformat()
    dialog = build_connect_dialog(page, "123456", "192.168.1.23:8443", format_fingerprint(FP), expires)
    dialog.actions[0].on_click(None)
    assert page.popped == 1
    for task in page.tasks:
        task.close()


def test_connect_dialog_marks_expired_code():
    page = _FakePage()
    expires = (_utcnow() - timedelta(seconds=1)).isoformat()
    dialog = build_connect_dialog(page, "123456", "192.168.1.23:8443", format_fingerprint(FP), expires)
    dialog.open = True
    asyncio.run(page.tasks[0])
    assert dialog.content.controls[4].value == label("devices.connect.expired")
