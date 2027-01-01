"""App constants and environment settings."""

import os
from pathlib import Path

APP_VERSION = "0.1.0"
# Same default as API_PORT in backend/app/config.py.
# Set RENTAPP_API_URL if API_PORT changes.
DEFAULT_API_URL = "https://127.0.0.1:8443"


def api_base_url() -> str:
    return os.environ.get("RENTAPP_API_URL", DEFAULT_API_URL).rstrip("/")


def cert_file() -> str:
    """Path of the app certificate the desktop trusts for HTTPS."""
    override = os.environ.get("RENTAPP_CERT_FILE")
    if override:
        return override
    return str(Path(__file__).resolve().parents[3] / "backend" / "data" / "certs" / "cert.pem")


def https_verify() -> str | bool:
    """Certificate file for HTTPS checks; normal system check if the file is missing."""
    path = cert_file()
    return path if Path(path).is_file() else True


def app_data_dir() -> Path:
    """Folder for app data, including saved receipt PDFs."""
    override = os.environ.get("RENTAPP_DATA_DIR")
    if override:
        return Path(override)
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(base) / "RentApp"
