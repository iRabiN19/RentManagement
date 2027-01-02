"""Check the short Nepali glossary against the app labels."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
GLOSSARY = REPO / "docs" / "NEPALI_GLOSSARY.md"


def _load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _labels():
    desktop = _load_module(REPO / "apps" / "desktop" / "src" / "labels.py", "desktop_labels")
    mobile = _load_module(REPO / "apps" / "mobile" / "src" / "labels.py", "mobile_labels")
    return desktop.NE, mobile.NE


def _glossary_rows():
    rows = []
    for line in GLOSSARY.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 3 or cells[0] == "English" or set(cells[0]) <= set("-: "):
            continue
        keys = re.findall(r"`([^`]+)`", cells[2])
        rows.append((cells[0], cells[1], keys))
    return rows


def _label_value(desktop: dict[str, str], mobile: dict[str, str], key: str) -> str:
    if key.startswith("mobile:"):
        return mobile[key.removeprefix("mobile:")]
    return desktop[key]


def test_glossary_covers_main_labels_with_expected_terms():
    desktop, mobile = _labels()
    rows = _glossary_rows()
    assert rows
    for english, nepali, keys in rows:
        assert keys, f"{english} has no label keys"
        for key in keys:
            value = _label_value(desktop, mobile, key)
            assert nepali in value, f"{key} should contain {nepali!r}, got {value!r}"


def test_desktop_and_mobile_shared_labels_match():
    desktop, mobile = _labels()
    pairs = [
        ("settings.language", "welcome.toggle"),
        ("login.username", "login.username"),
        ("login.password", "login.password"),
        ("properties.back", "login.back"),
        ("properties.back", "pair.back"),
        ("properties.back", "diag.back"),
    ]
    for desktop_key, mobile_key in pairs:
        assert desktop[desktop_key] == mobile[mobile_key], (
            f"{desktop_key} and mobile:{mobile_key} should use the same Nepali word"
        )
