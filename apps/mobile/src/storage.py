"""App data folder helper for the mobile app."""

from __future__ import annotations

import os
from pathlib import Path

import flet as ft


async def get_data_dir(page: ft.Page) -> str:
    sp = ft.StoragePaths()
    base = await sp.get_application_support_directory()
    path = os.path.join(base, "rentapp")
    os.makedirs(path, exist_ok=True)
    return path


def db_path(data_dir: str) -> str:
    return os.path.join(data_dir, "rentapp_local.db")


# Fallback for the device token (Phase 8): SecureStorage is not available in
# Flet 1.2.2, so the token is kept in an app-private file. RISK: this file is
# not protected by the OS keystore; anyone with device access could read it.
TOKEN_FILE_NAME = "device_token"


def token_path(data_dir: str) -> str:
    return os.path.join(data_dir, TOKEN_FILE_NAME)


def write_token(data_dir: str, value: str) -> None:
    with open(token_path(data_dir), "w", encoding="utf-8") as f:
        f.write(value)


def read_token(data_dir: str) -> str | None:
    path = token_path(data_dir)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return f.read()


def delete_token(data_dir: str) -> None:
    path = token_path(data_dir)
    if os.path.exists(path):
        os.remove(path)