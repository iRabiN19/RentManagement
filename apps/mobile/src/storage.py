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