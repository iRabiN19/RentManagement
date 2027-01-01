import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BACKEND = Path(__file__).resolve().parents[3] / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.api.error_codes import API_ERROR_CODES
from src.labels import EN

CLIENT_ONLY_ERROR_CODES = {"HTTP_ERROR", "PAIRING_LOCAL_ONLY", "PROPERTY_ARCHIVED", "UNKNOWN"}


def test_desktop_error_labels_are_valid_codes():
    codes = {key.split(".", 1)[1] for key in EN if key.startswith("error.")}
    assert codes <= set(API_ERROR_CODES) | CLIENT_ONLY_ERROR_CODES