"""Pairing screen: type the code shown on the PC and check the PC certificate."""

from __future__ import annotations

from typing import Any

import flet as ft

from src.labels import label
from src.pc_client import (
    DEFAULT_PORT,
    fetch_fingerprint,
    normalize_host,
    pc_request,
)
from src.storage import (
    clear_pc_fingerprint,
    read_last_host,
    read_pc_fingerprint,
    write_last_host,
    write_last_port,
    write_pc_fingerprint,
    write_token,
)
from src.views.glass import BRAND_TEAL

CLAIM_PATH = "/api/v1/pairing/claim"
_ERROR_LABELS = {
    "PAIR_CODE_EXPIRED": "pair.error.expired",
    "PAIR_CODE_USED": "pair.error.used",
    "PAIR_UNREACHABLE": "pair.error.unreachable",
    "PAIR_CERT_CHANGED": "pair.error.cert_changed",
}


def is_valid_code(value: str) -> bool:
    return len(value) == 6 and value.isdigit()


def format_fingerprint(value: str) -> str:
    """Group a hex fingerprint in fours for comparing with the PC screen."""
    text = (value or "").strip().lower()
    return " ".join(text[i : i + 4] for i in range(0, len(text), 4)).upper()


def claim_device(
    host: str,
    port: Any,
    code: str,
    device_name: str = "Phone",
    expected_fingerprint: str | None = None,
) -> dict:
    """Claim a pairing code. The PC certificate must match the pin first."""
    if expected_fingerprint is None:
        expected_fingerprint = fetch_fingerprint(host, port)
    return pc_request(
        host,
        port,
        "POST",
        CLAIM_PATH,
        expected_fingerprint,
        payload={"code": code, "device_name": device_name},
    )


def build_pairing_view(page: ft.Page, state: dict, show) -> ft.Control:
    lang = state.get("lang", "ne")
    data_dir = state.get("data_dir")

    prefill = state.get("pair_prefill") or {}
    host_field = ft.TextField(
        label=label(lang, "pair.host"),
        hint_text="192.168.1.23",
        value=prefill.get("host") or read_last_host(data_dir) or "",
    )
    port_field = ft.TextField(
        label=label(lang, "pair.port"), value=prefill.get("port") or DEFAULT_PORT
    )
    code_field = ft.TextField(label=label(lang, "pair.code"), value=prefill.get("code") or "")
    status_text = ft.Text("")
    trust_caption = ft.Text(label(lang, "pair.fingerprint"))
    trust_code = ft.Text("", weight=ft.FontWeight.BOLD, selectable=True)
    trust_button = ft.Button(content=label(lang, "pair.confirm"))
    trust_box = ft.Column([trust_caption, trust_code, trust_button], visible=False, spacing=8)
    reset_button = ft.TextButton(content=label(lang, "pair.reset_trust"), visible=False)
    pending: dict[str, str] = {}

    def go_back(e=None):
        state["view"] = "welcome"
        show()

    def show_error(key: str, with_reconnect: bool = False) -> None:
        message = label(lang, key)
        if with_reconnect:
            message = f"{message}. {label(lang, 'pair.reconnect')}"
        status_text.value = message
        status_text.color = ft.Colors.ERROR
        page.update()

    def finish_pair(host: str, port: str, code: str, fingerprint: str) -> None:
        try:
            result = claim_device(host, port, code, expected_fingerprint=fingerprint)
        except RuntimeError as exc:
            show_error(_ERROR_LABELS.get(str(exc), "pair.error.invalid_code"), with_reconnect=True)
            return
        token = result.get("device_token")
        if data_dir and token:
            write_token(data_dir, token)
            write_last_host(data_dir, host)
            write_last_port(data_dir, port)
            write_pc_fingerprint(data_dir, fingerprint)
        state.pop("pair_prefill", None)
        state.pop("pair_expected_fingerprint", None)
        state["notice"] = label(lang, "pair.success")
        state["view"] = "login"
        show()

    def confirm_pair(e=None):
        if pending:
            finish_pair(**pending)

    trust_button.on_click = confirm_pair

    def do_pair(e=None):
        host = normalize_host(host_field.value or "")
        port = (port_field.value or DEFAULT_PORT).strip()
        code = (code_field.value or "").strip()
        status_text.value = ""
        reset_button.visible = False
        trust_box.visible = False
        if not host:
            show_error("pair.error.host_required")
            return
        if not is_valid_code(code):
            show_error("pair.error.invalid_code")
            return
        try:
            fingerprint = fetch_fingerprint(host, port)
        except RuntimeError:
            show_error("pair.error.unreachable", with_reconnect=True)
            return
        saved = read_pc_fingerprint(data_dir)
        expected = state.get("pair_expected_fingerprint")
        if saved and saved != fingerprint:
            show_error("pair.error.cert_changed")
            reset_button.visible = True
            page.update()
            return
        if expected and expected.lower() != fingerprint.lower():
            show_error("pair.error.cert_changed")
            reset_button.visible = True
            page.update()
            return
        # QR pairing carries the fingerprint, so no manual comparison is needed.
        if expected or saved == fingerprint:
            pending.update(host=host, port=port, code=code, fingerprint=fingerprint)
            finish_pair(**pending)
            return
        pending.update(host=host, port=port, code=code, fingerprint=fingerprint)
        # First typed pairing with this PC: compare the fingerprint with the PC screen.
        trust_code.value = format_fingerprint(fingerprint)
        trust_box.visible = True
        page.update()

    def reset_trust(e=None):
        if data_dir:
            clear_pc_fingerprint(data_dir)
        state.pop("pair_expected_fingerprint", None)
        if state.get("pair_prefill"):
            state["pair_prefill"]["fingerprint"] = None
        status_text.value = ""
        reset_button.visible = False
        page.update()

    return ft.Column(
        [
            ft.Row(
                [
                    ft.Text(label(lang, "pair.title"), size=22, weight=ft.FontWeight.BOLD),
                    ft.TextButton(content=label(lang, "pair.back"), on_click=go_back),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            ft.Text(label(lang, "pair.instruction"), size=14),
            host_field,
            port_field,
            code_field,
            ft.Button(
                content=label(lang, "pair.submit"),
                on_click=lambda e: page.run_thread(do_pair),
                style=ft.ButtonStyle(bgcolor=BRAND_TEAL, color=ft.Colors.WHITE),
            ),
            trust_box,
            status_text,
            reset_button,
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
    )
