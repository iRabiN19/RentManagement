"""Skeleton screen shown while the app starts."""

import flet as ft


def _bar(width: int | None, height: int, radius: int = 12) -> ft.Control:
    block = ft.Container(
        width=width,
        height=height,
        border_radius=radius,
        bgcolor=ft.Colors.with_opacity(0.7, ft.Colors.WHITE),
    )
    if width is None:
        # A Row lets the bar take the full column width.
        return ft.Row([ft.Container(content=block, expand=True)])
    return block


def build_skeleton_view() -> ft.Control:
    return ft.Container(
        key="skeleton_view",
        expand=True,
        padding=24,
        content=ft.Column(
            [
                _bar(210, 44, 14),
                _bar(84, 16, 8),
                ft.Container(height=8),
                _bar(None, 150, 18),
                ft.Container(height=8),
                _bar(220, 16, 8),
                _bar(150, 16, 8),
                _bar(200, 48, 24),
            ],
            spacing=16,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )
