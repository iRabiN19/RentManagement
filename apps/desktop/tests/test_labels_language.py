import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.labels import EN, NE, label, set_language


def test_english_and_nepali_have_same_keys():
    assert set(EN) == set(NE)


def test_missing_nepali_key_falls_back_to_english_with_warning(caplog):
    set_language("ne")
    key = "app.title"
    original = NE.pop(key)
    try:
        with caplog.at_level(logging.WARNING):
            result = label(key)
        assert result == EN[key]
        assert any(key in record.message for record in caplog.records)
    finally:
        NE[key] = original


def test_placeholder_formats_in_both_languages():
    set_language("en")
    assert label("shell.logged_in", name="Ram") == EN["shell.logged_in"].format(name="Ram")
    set_language("ne")
    assert label("shell.logged_in", name="Ram") == NE["shell.logged_in"].format(name="Ram")
