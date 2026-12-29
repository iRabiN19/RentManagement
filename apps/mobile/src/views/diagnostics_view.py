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
from src.version import APP_VERSION
from src.views.glass import TEXT_DARK, TEXT_MUTED, glass_panel

_STATUS_COLORS = {
    "ok": ft.Colors.GREEN,
    "failed": ft.Colors.RED,
    "info": ft.Colors.BLUE,
}


def _card(lang: str, key: str, status: str, *body: ft.Control) -> ft.Control:
    return glass_panel(
        ft.Column(
            [
                ft.Row(
                    [
                        ft.Text(label(lang, key), weight=ft.FontWeight.BOLD, color=TEXT_DARK),
                        ft.Text(
                            label(lang, f"status.{status}"),
                            color=_STATUS_COLORS[status],
                            weight=ft.FontWeight.BOLD,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                *body,
            ],
            spacing=4,
        ),
        radius=20,
        padding=12,
    )


async def _device_text(page) -> str:
    try:
        info = await page.get_device_info()
    except Exception:
        return ""
    if isinstance(info, ft.AndroidDeviceInfo):
        name = " ".join(p for p in (info.manufacturer, info.model) if p)
        return f"{name} Android {info.version.release} (API {info.version.sdk})"
    if isinstance(info, ft.WindowsDeviceInfo):
        return (
            f"{info.computer_name} Windows {info.major_version}.{info.minor_version} "
            f"build {info.build_number}"
        )
    return ""


def build_diagnostics_view(page, state, show) -> ft.Control:
    lang = state["lang"]
    results_col = ft.Column(spacing=8)

    async def run_checks():
        data_dir = await get_data_dir()
        device = await _device_text(page)
        items = [
            run_app_info(APP_VERSION, data_dir, device),
            run_sqlite_check(data_dir),
            run_secure_storage_check(data_dir),
            run_rentcore_check(),
            run_scanner_probe(),
        ]
        results_col.controls[:] = [
            _card(lang, r["key"], r["status"], ft.Text(r["detail"], size=11, color=TEXT_MUTED))
            for r in items
        ]
        results_col.controls.append(
            _card(
                lang,
                "check.font",
                "info",
                ft.Text(label(lang, "diag.font_instruction"), size=11, color=TEXT_MUTED),
                ft.Text(FONT_SAMPLE, size=18, color=TEXT_DARK),
                ft.Text(" ".join(MONTHS_NE), size=14, color=TEXT_DARK),
            )
        )
        page.update()

    def go_back(e):
        state["view"] = "welcome"
        show()

    return ft.Column(
        [
            ft.Row(
                [
                    ft.Text(label(lang, "diag.title"), size=22, weight=ft.FontWeight.BOLD, color=TEXT_DARK),
                    ft.TextButton(content=label(lang, "diag.back"), on_click=go_back),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            ft.Button(content=label(lang, "diag.run"), on_click=lambda e: page.run_task(run_checks)),
            results_col,
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
    )
