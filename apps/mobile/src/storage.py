"""App data folder and device token file helpers for the mobile app."""

from __future__ import annotations

import json
from pathlib import Path

import flet as ft

LANGUAGES = ("ne", "en")


async def get_data_dir() -> str:
    base = await ft.StoragePaths().get_application_support_directory()
    path = Path(base) / "rentapp"
    path.mkdir(parents=True, exist_ok=True)
    return str(path)


def db_path(data_dir: str) -> str:
    return str(Path(data_dir) / "rentapp_local.db")


def _settings_file(data_dir: str) -> Path:
    return Path(data_dir) / "settings.json"


def read_language(data_dir: str) -> str:
    """Return the saved language, or Nepali when nothing valid is saved."""
    try:
        data = json.loads(_settings_file(data_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "ne"
    lang = data.get("language") if isinstance(data, dict) else None
    return lang if lang in LANGUAGES else "ne"


def write_language(data_dir: str, lang: str) -> None:
    if lang not in LANGUAGES:
        return
    try:
        _settings_file(data_dir).write_text(
            json.dumps({"language": lang}), encoding="utf-8"
        )
    except OSError:
        pass


# Fallback for the device token (Phase 8): Flet 1.2.2 has no SecureStorage, so
# the token is kept in an app-private file. RISK: this file is not protected by
# the OS keystore; anyone with device access could read it.
def _token_file(data_dir: str) -> Path:
    return Path(data_dir) / "device_token"


def write_token(data_dir: str, value: str) -> None:
    _token_file(data_dir).write_text(value, encoding="utf-8")


def read_token(data_dir: str) -> str | None:
    try:
        return _token_file(data_dir).read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def delete_token(data_dir: str) -> None:
    _token_file(data_dir).unlink(missing_ok=True)
