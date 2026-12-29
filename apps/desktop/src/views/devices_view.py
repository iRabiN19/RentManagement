"""Devices screen: list of paired phones and Revoke action for a lost phone."""

from typing import Any

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.widgets import card
from src.labels import error_message, label
from src.state import AppState


def format_last_sync(value: Any) -> str:
    """Return a display string for last_sync_at; None becomes 'Never'."""
    if not value:
        return label("devices.last_sync.never")
    return str(value)


def status_label(is_revoked: bool) -> str:
    if is_revoked:
        return label("devices.status.revoked")
    return label("devices.status.active")


def build_devices_view(page: ft.Page, state: AppState) -> ft.Control:
    body = ft.Column([ft.Text(label("common.loading"))], spacing=12)
    root = ft.Column(
        [
            ft.Text(label("devices.heading"), size=24, weight=ft.FontWeight.BOLD),
            ft.Text(label("devices.subtitle"), size=12),
            body,
        ],
        spacing=16,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    list_column = ft.Column(spacing=8)
    status_text = ft.Text("")

    def render_rows(devices: list[dict[str, Any]]) -> None:
        list_column.controls.clear()
        if not devices:
            list_column.controls.append(ft.Text(label("devices.empty")))
            return
        for device in devices:
            is_revoked = bool(device.get("is_revoked"))
            revoke_button = ft.TextButton(
                content=label("devices.revoke"),
                disabled=is_revoked,
                on_click=lambda e, d=device: confirm_revoke(d),
            )
            list_column.controls.append(
                card(
                    ft.Row(
                        [
                            ft.Text(str(device.get("name", "")), expand=True),
                            ft.Text(format_last_sync(device.get("paired_at")), width=160),
                            ft.Text(format_last_sync(device.get("last_sync_at")), width=160),
                            ft.Text(status_label(is_revoked), width=80),
                            revoke_button,
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    )
                )
            )

    def load() -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            data = client.list_devices()
        except ApiUnreachable:
            body.controls = [ft.Text(label("startup.unreachable"), color=ft.Colors.ERROR)]
            page.update()
            return
        except ApiError as exc:
            body.controls = [
                ft.Text(error_message(exc.code, exc.params), color=ft.Colors.ERROR)
            ]
            page.update()
            return
        finally:
            client.close()
        devices = data.get("items", []) if isinstance(data, dict) else []
        list_column.controls.clear()
        render_rows(devices)
        body.controls = [
            ft.Row(
                [
                    ft.TextButton(content=label("devices.refresh"), on_click=lambda e: page.run_thread(load)),
                ]
            ),
            list_column,
            status_text,
        ]
        page.update()

    def confirm_revoke(device: dict[str, Any]) -> None:
        def do_revoke() -> None:
            client = ApiClient(state.base_url, state.token)
            try:
                client.revoke_device(int(device["id"]))
            except ApiUnreachable:
                status_text.value = label("startup.unreachable")
                status_text.color = ft.Colors.ERROR
            except ApiError as exc:
                status_text.value = error_message(exc.code, exc.params)
                status_text.color = ft.Colors.ERROR
            else:
                status_text.value = label("devices.revoked_ok")
                status_text.color = ft.Colors.PRIMARY
                page.run_thread(load)
            finally:
                client.close()
                page.update()

        dialog = ft.AlertDialog(
            title=ft.Text(label("devices.revoke.confirm_title")),
            content=ft.Text(label("devices.revoke.confirm_body")),
            actions=[
                ft.TextButton(content=label("devices.revoke.confirm_no"), on_click=lambda e: close_dialog(dialog)),
                ft.TextButton(
                    content=label("devices.revoke.confirm_yes"),
                    on_click=lambda e: (close_dialog(dialog), page.run_thread(do_revoke)),
                ),
            ],
        )
        page.dialog = dialog
        dialog.open = True
        page.update()

    def close_dialog(dialog: ft.AlertDialog) -> None:
        dialog.open = False
        page.dialog = None
        page.update()

    page.run_thread(load)
    return root