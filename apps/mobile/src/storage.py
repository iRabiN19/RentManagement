"""App data folder, settings, and device token helpers for the mobile app."""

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


def _app_file(data_dir: str, name: str) -> Path:
    return Path(data_dir) / name


def read_language(data_dir: str) -> str:
    """Return the saved language, or Nepali when nothing valid is saved."""
    try:
        data = json.loads(_app_file(data_dir, "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "ne"
    lang = data.get("language") if isinstance(data, dict) else None
    return lang if lang in LANGUAGES else "ne"


def write_language(data_dir: str, lang: str) -> None:
    if lang not in LANGUAGES:
        return
    try:
        _app_file(data_dir, "settings.json").write_text(
            json.dumps({"language": lang}), encoding="utf-8"
        )
    except OSError:
        pass


# Fallback for the device token (Phase 8): Flet 1.2.2 has no SecureStorage, so
# the token is kept in an app-private file. RISK: this file is not protected by
# the OS keystore; anyone with device access could read it.
def write_token(data_dir: str, value: str) -> None:
    _app_file(data_dir, "device_token").write_text(value, encoding="utf-8")


def read_token(data_dir: str) -> str | None:
    try:
        return _app_file(data_dir, "device_token").read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def delete_token(data_dir: str) -> None:
    _app_file(data_dir, "device_token").unlink(missing_ok=True)


def write_session_token(data_dir: str, value: str) -> None:
    _app_file(data_dir, "session_token").write_text(value, encoding="utf-8")


def read_session_token(data_dir: str | None) -> str | None:
    if not data_dir:
        return None
    try:
        value = _app_file(data_dir, "session_token").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return value or None


def delete_session_token(data_dir: str) -> None:
    _app_file(data_dir, "session_token").unlink(missing_ok=True)


def read_last_host(data_dir: str | None) -> str | None:
    if not data_dir:
        return None
    try:
        value = _app_file(data_dir, "last_host").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return value or None


def write_last_host(data_dir: str, value: str) -> None:
    try:
        _app_file(data_dir, "last_host").write_text(value.strip(), encoding="utf-8")
    except OSError:
        pass


def read_last_port(data_dir: str | None) -> str | None:
    if not data_dir:
        return None
    try:
        value = _app_file(data_dir, "last_port").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return value or None


def write_last_port(data_dir: str, value: str | int) -> None:
    try:
        _app_file(data_dir, "last_port").write_text(str(value).strip(), encoding="utf-8")
    except OSError:
        pass


# Fingerprint of the paired PC's certificate. Later HTTPS calls must match it.
def read_pc_fingerprint(data_dir: str | None) -> str | None:
    if not data_dir:
        return None
    try:
        value = _app_file(data_dir, "pc_cert_sha256").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return value or None


def write_pc_fingerprint(data_dir: str, value: str) -> None:
    try:
        _app_file(data_dir, "pc_cert_sha256").write_text(value.strip(), encoding="utf-8")
    except OSError:
        pass


def clear_pc_fingerprint(data_dir: str) -> None:
    _app_file(data_dir, "pc_cert_sha256").unlink(missing_ok=True)
