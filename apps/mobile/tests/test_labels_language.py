import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.labels import EN, NE, label


def test_english_and_nepali_have_same_keys():
    assert set(EN) == set(NE)


def test_placeholder_formats_in_both_languages():
    assert label("en", "login.pc", host="192.168.1.1") == EN["login.pc"].format(host="192.168.1.1")
    assert label("ne", "login.pc", host="192.168.1.1") == NE["login.pc"].format(host="192.168.1.1")
