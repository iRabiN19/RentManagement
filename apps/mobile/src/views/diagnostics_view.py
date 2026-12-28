"""Diagnostics view."""

import flet as ft

from src.checks import (
    run_app_info,
    run_rentcore_check,
    run_scanner_probe,
    run_secure_storage_check,
    run_sqlite_check,
)
from src.labels import FONT_SAMPLE, MONTHS_NE, label
from src.storage import get_data_dir


def _card(result: dict) -> ft.Control:
    status = "OK" if result["ok"] else "FAILED"
    color = ft.Colors.GREEN if result["ok"] else ft.Colors.RED
    return ft.Card(
        content=ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text(result["name"], weight=ft.FontWeight.BOLD),
                            ft.Text(status, color=color, weight=ft.FontWeight.BOLD),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Text(result["detail"], size=11),
                ],
                spacing=4,
            ),
            padding=10,
        )
    )


def build_diagnostics_view(page, state, show) -> ft.Control:
    lang = state["lang"]
    results_col = ft.Column(spacing=8)
    status_text = ft.Text("")

    async def run_checks(e=None):
        status_text.value = "..."
        page.update()
        data_dir = await get_data_dir(page)
        items = [
            run_app_info("0.1.0", data_dir),
            run_sqlite_check(data_dir),
            run_secure_storage_check(data_dir),
            run_rentcore_check(),
            run_scanner_probe(),
        ]
        results_col.controls.clear()
        for r in items:
            results_col.controls.append(_card(r))
        # Nepali font info card
        results_col.controls.append(
            ft.Card(
                content=ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(label(lang, "check.font"), weight=ft.FontWeight.BOLD),
                            ft.Text(label(lang, "diag.font_instruction"), size=11),
                            ft.Text(FONT_SAMPLE, size=18),
                            ft.Text(" ".join(MONTHS_NE), size=14),
                        ],
                        spacing=4,
                    ),
                    padding=10,
                )
            )
        )
        status_text.value = ""
        page.update()

    def go_back(e):
        state["view"] = "welcome"
        show()

    def scan(e):
        # Scanner not included in this build.
        pass

    return ft.Column(
        [
            ft.Row(
                [
                    ft.Text(label(lang, "diag.title"), size=22, weight=ft.FontWeight.BOLD),
                    ft.TextButton(content=label(lang, "diag.back"), on_click=go_back),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            ft.Button(content=label(lang, "diag.run"), on_click=lambda e: page.run_task(run_checks)),
            status_text,
            results_col,
            ft.Button(content=label(lang, "diag.scanner"), on_click=scan),
            ft.Text(label(lang, "diag.scanner_unavailable"), size=11),
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
    )