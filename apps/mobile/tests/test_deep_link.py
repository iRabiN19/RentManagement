"""Deep-link parsing for QR pairing."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "apps" / "mobile") not in sys.path:
    sys.path.insert(0, str(ROOT / "apps" / "mobile"))

from src.deep_link import parse_pair_link


def test_parse_custom_scheme_link():
    result = parse_pair_link(
        "gharbhadha://pair?host=192.168.1.23&port=8443&code=123456&fingerprint=abc123"
    )
    assert result == {
        "host": "192.168.1.23",
        "port": "8443",
        "code": "123456",
        "fingerprint": "abc123",
    }


def test_parse_path_link():
    result = parse_pair_link("/pair?host=10.0.0.5&code=654321")
    assert result["host"] == "10.0.0.5"
    assert result["port"] == "8443"
    assert result["code"] == "654321"
    assert result["fingerprint"] is None


def test_reject_link_without_host():
    assert parse_pair_link("gharbhadha://pair?code=123456") is None


def test_reject_unrelated_route():
    assert parse_pair_link("/welcome") is None
