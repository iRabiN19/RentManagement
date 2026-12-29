"""Welcome view."""

import flet as ft

from src.labels import label
from src.storage import write_language
from src.version import APP_VERSION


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

    return ft.Column(
        [
            ft.Text(label(lang, "welcome.title"), size=32, weight=ft.FontWeight.BOLD),
            ft.Text(APP_VERSION, size=12),
            ft.Card(
                content=ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(label(lang, "welcome.status"), size=16, weight=ft.FontWeight.BOLD),
                            ft.Text(label(lang, "welcome.note"), size=12),
                        ],
                        spacing=4,
                    ),
                    padding=12,
                )
            ),
            ft.Row(
                [
                    ft.Text(label(lang, "welcome.toggle")),
                    ft.Switch(value=(lang == "en"), on_change=toggle_lang),
                ]
            ),
            ft.Button(content=label(lang, "welcome.checks"), on_click=go_checks),
        ],
        spacing=16,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )