import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "apps" / "mobile") not in sys.path:
    sys.path.insert(0, str(ROOT / "apps" / "mobile"))
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

from app.api.error_codes import API_ERROR_CODES
from src.labels import EN, NE
from src.views.login_view import _ERROR_LABELS as LOGIN_ERROR_LABELS
from src.views.pairing_view import _ERROR_LABELS as PAIRING_ERROR_LABELS

CLIENT_ONLY_ERROR_CODES = {
    "NOT_PAIRED",
    "PAIR_CERT_CHANGED",
    "PAIR_UNREACHABLE",
    "REQUEST_FAILED",
}


def test_mobile_error_labels_are_valid_codes():
    codes = set(LOGIN_ERROR_LABELS) | set(PAIRING_ERROR_LABELS)
    assert codes <= set(API_ERROR_CODES) | CLIENT_ONLY_ERROR_CODES


def test_mobile_error_labels_have_text():
    for labels in (LOGIN_ERROR_LABELS, PAIRING_ERROR_LABELS):
        for code, key in labels.items():
            assert key in EN, f"Missing English text for {code}: {key}"
            assert key in NE, f"Missing Nepali text for {code}: {key}"