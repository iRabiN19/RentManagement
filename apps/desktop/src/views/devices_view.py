"""Devices screen: connect a phone, list paired phones, revoke a lost phone."""

import asyncio
import base64
import io
import math
from datetime import datetime, timezone
from typing import Any

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.localized import loc_text, loc_text_button
from src.components.widgets import card
from src.labels import error_message, label
from src.state import AppState

_FAILED = object()


def format_last_sync(value: Any) -> str:
    """Return a display string for a timestamp; None or empty becomes 'Never'."""
    return str(value) if value else label("devices.last_sync.never")


def status_label(is_revoked: bool) -> str:
    return label("devices.status.revoked" if is_revoked else "devices.status.active")


def seconds_left(expires_at: str, now: datetime | None = None) -> int:
    """Return whole seconds until expires_at (naive UTC ISO time), never below zero."""
    expires = datetime.fromisoformat(expires_at)
    current = now or datetime.now(timezone.utc).replace(tzinfo=None)
    return max(0, math.ceil((expires - current).total_seconds()))


def format_countdown(seconds: int) -> str:
    return f"{seconds // 60}:{seconds % 60:02d}"


def countdown_label(expires_at: str, now: datetime | None = None) -> str:
    remaining = seconds_left(expires_at, now)
    if remaining <= 0:
        return label("devices.connect.expired")
    return label("devices.connect.countdown", time=format_countdown(remaining))


def format_fingerprint(value: str) -> str:
    """Group a hex fingerprint in fours, the same way the phone shows it."""
    text = value.strip().lower()
    return " ".join(text[i : i + 4] for i in range(0, len(text), 4)).upper()


def make_pair_qr(url: str) -> str:
    """Return a base64 PNG QR code for the pairing deep link."""
    import qrcode

    image = qrcode.make(url)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def build_connect_dialog(
    page: ft.Page,
    code: str,
    address: str,
    fingerprint: str,
    expires_at: str,
    qr_base64: str | None = None,
) -> ft.AlertDialog:
    """Dialog with the typed code, the PC address, the certificate fingerprint and a countdown."""
    countdown_text = loc_text(render=lambda: countdown_label(expires_at))
    dialog = ft.AlertDialog(
        title=loc_text("devices.connect.title"),
        content=ft.Column(
            [
                loc_text("devices.connect.instruction"),
                ft.Text(code, size=32, weight=ft.FontWeight.BOLD, selectable=True),
                loc_text(render=lambda: label("devices.connect.address", address=address)),
                loc_text(render=lambda: label("devices.connect.fingerprint", fingerprint=fingerprint), selectable=True),
                countdown_text,
                loc_text("devices.connect.qr_instruction") if qr_base64 else ft.Container(height=0),
                ft.Image(src_base64=qr_base64, width=180, height=180) if qr_base64 else ft.Container(height=0),
            ],
            tight=True,
            spacing=12,
        ),
        actions=[
            loc_text_button("devices.connect.close", on_click=lambda e: page.pop_dialog())
        ],
    )

    async def tick() -> None:
        while dialog.open:
            remaining = seconds_left(expires_at)
            countdown_text.value = countdown_label(expires_at)
            page.update()
            if remaining <= 0:
                break
            await asyncio.sleep(1)

    page.run_task(tick)
    return dialog


def build_devices_view(page: ft.Page, state: AppState) -> ft.Control:
    body = ft.Column([ft.Text(label("common.loading"))], spacing=12)
    status_text = ft.Text("")
    header_row = ft.Row(
        [
            ft.Text(label("devices.col.name"), weight=ft.FontWeight.BOLD, expand=True),
            ft.Text(label("devices.col.paired"), weight=ft.FontWeight.BOLD, width=160),
            ft.Text(label("devices.col.last_sync"), weight=ft.FontWeight.BOLD, width=160),
            ft.Text(label("devices.col.status"), weight=ft.FontWeight.BOLD, width=80),
        ],
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )
    list_column = ft.Column(spacing=8)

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

    def show_status(message: str, ok: bool = False) -> None:
        status_text.value = message
        status_text.color = ft.Colors.PRIMARY if ok else ft.Colors.ERROR
        page.update()

    def call_api(action) -> Any:
        """Run action(client); return _FAILED after showing any error in the status line."""
        client = ApiClient(state.base_url, state.token)
        try:
            return action(client)
        except ApiUnreachable:
            show_status(label("startup.unreachable"))
        except ApiError as exc:
            show_status(error_message(exc.code, exc.params))
        finally:
            client.close()
        return _FAILED

    def render_rows(devices: list[dict[str, Any]]) -> None:
        list_column.controls.clear()
        if not devices:
            list_column.controls.append(ft.Text(label("devices.empty")))
            return
        for device in devices:
            is_revoked = bool(device.get("is_revoked"))
            list_column.controls.append(
                card(
                    ft.Row(
                        [
                            ft.Text(str(device.get("name", "")), expand=True),
                            ft.Text(format_last_sync(device.get("paired_at")), width=160),
                            ft.Text(format_last_sync(device.get("last_sync_at")), width=160),
                            ft.Text(status_label(is_revoked), width=80),
                            ft.TextButton(
                                content=label("devices.revoke"),
                                disabled=is_revoked,
                                on_click=lambda e, d=device: confirm_revoke(d),
                            ),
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
            body.controls = [ft.Text(error_message(exc.code, exc.params), color=ft.Colors.ERROR)]
            page.update()
            return
        finally:
            client.close()
        render_rows(data.get("items", []))
        body.controls = [
            ft.Row(
                [
                    ft.Button(content=label("devices.connect"), on_click=lambda e: page.run_thread(connect_phone)),
                    ft.TextButton(content=label("devices.refresh"), on_click=lambda e: page.run_thread(load)),
                ],
                spacing=8,
            ),
            header_row,
            list_column,
            status_text,
        ]
        page.update()

    def connect_phone() -> None:
        session = call_api(lambda client: client.create_pairing_session())
        if session is _FAILED:
            return
        show_status("")
        qr_url = (
            f"gharbhadha://pair?p={session['host']},{session['port']},"
            f"{session['code']},{session['fingerprint']}"
        )
        qr_base64 = make_pair_qr(qr_url)
        page.show_dialog(
            build_connect_dialog(
                page,
                code=session["code"],
                address=f"{session['host']}:{session['port']}",
                fingerprint=format_fingerprint(session["fingerprint"]),
                expires_at=session["expires_at"],
                qr_base64=qr_base64,
            )
        )

    def do_revoke(device: dict[str, Any]) -> None:
        if call_api(lambda client: client.revoke_device(device["id"])) is _FAILED:
            return
        show_status(label("devices.revoked_ok"), ok=True)
        load()

    def confirm_revoke(device: dict[str, Any]) -> None:
        dialog = ft.AlertDialog(
            title=loc_text("devices.revoke.confirm_title"),
            content=loc_text("devices.revoke.confirm_body"),
            actions=[
                loc_text_button("devices.revoke.confirm_no", on_click=lambda e: page.pop_dialog()),
                loc_text_button(
                    "devices.revoke.confirm_yes",
                    on_click=lambda e: (page.pop_dialog(), page.run_thread(lambda: do_revoke(device))),
                ),
            ],
        )
        page.show_dialog(dialog)

    page.run_thread(load)
    return root
