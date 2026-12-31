"""Welcome view."""

import flet as ft

from src.labels import label
from src.storage import write_language
from src.version import APP_VERSION
from src.views.glass import BRAND_TEAL, TEXT_DARK, TEXT_MUTED, TEXT_SUBTLE, glass_panel


def build_welcome_view(page, state, show) -> ft.Control:
    lang = state["lang"]

    def toggle_lang(e):
        state["lang"] = "en" if state["lang"] == "ne" else "ne"
        if state.get("data_dir"):
            write_language(state["data_dir"], state["lang"])
        show()

    def go_checks(e):
        state["view"] = "diagnostics"
        show()

    def go_pair(e):
        state["view"] = "pair"
        show()

    def go_login(e):
        state["view"] = "login"
        show()

    status = state.pop("notice", None) or label(lang, "welcome.status")

    return ft.Column(
        [
            ft.Text(label(lang, "welcome.title"), size=32, weight=ft.FontWeight.BOLD, color=TEXT_DARK),
            ft.Text(APP_VERSION, size=12, color=TEXT_SUBTLE),
            glass_panel(
                ft.Column(
                    [
                        ft.Text(status, size=16, weight=ft.FontWeight.BOLD, color=TEXT_DARK),
                        ft.Text(label(lang, "welcome.note"), size=12, color=TEXT_MUTED),
                    ],
                    spacing=4,
                ),
            ),
            glass_panel(
                ft.Row(
                    [
                        ft.Switch(
                            label=label(lang, "welcome.toggle"),
                            label_position=ft.LabelPosition.LEFT,
                            label_text_style=ft.TextStyle(size=16, color=TEXT_DARK),
                            value=(lang == "en"),
                            on_change=toggle_lang,
                            active_color=BRAND_TEAL,
                            active_track_color=ft.Colors.with_opacity(0.35, BRAND_TEAL),
                            inactive_track_color=ft.Colors.with_opacity(0.18, ft.Colors.BLACK),
                            expand=True,
                        ),
                    ],
                    width=260,
                ),
                radius=32,
                padding=12,
            ),
            ft.Button(
                content=label(lang, "welcome.pair"),
                on_click=go_pair,
                style=ft.ButtonStyle(bgcolor=BRAND_TEAL, color=ft.Colors.WHITE),
            ),
            ft.Button(
                content=label(lang, "welcome.login"),
                on_click=go_login,
                style=ft.ButtonStyle(bgcolor=BRAND_TEAL, color=ft.Colors.WHITE),
            ),
            ft.Button(
                content=label(lang, "welcome.checks"),
                on_click=go_checks,
            ),
        ],
        spacing=16,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )
