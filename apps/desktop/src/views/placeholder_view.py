"""Placeholder pages for features that arrive in later phases."""

import flet as ft

from src.labels import label


def build_placeholder_view(key: str) -> ft.Control:
    return ft.Column(
        [
            ft.Text(label(f"nav.{key}"), size=24, weight=ft.FontWeight.BOLD),
            ft.Text(label(f"placeholder.{key}"), size=16),
        ],
        spacing=12,
    )
