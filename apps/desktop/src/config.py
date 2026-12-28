"""App constants and environment settings."""

import os

APP_VERSION = "0.1.0"
DEFAULT_API_URL = "http://127.0.0.1:8000"


def api_base_url() -> str:
    return os.environ.get("RENTAPP_API_URL", DEFAULT_API_URL).rstrip("/")
