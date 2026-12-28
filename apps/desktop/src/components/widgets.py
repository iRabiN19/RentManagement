"""Small shared UI building blocks."""

import flet as ft


def card(content: ft.Control) -> ft.Container:
    if isinstance(content, ft.Column):
        content.tight = True
    return ft.Container(
        content=content,
        padding=24,
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
        border_radius=12,
    )


def centered(content: ft.Control, width: int = 420) -> ft.Row:
    """Place a form in the middle of the window."""
    return ft.Row(
        [ft.Container(content=content, width=width)],
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        expand=True,
    )
