"""Pairing screen: type the code shown on the PC and check the PC certificate."""

from __future__ import annotations

import hashlib
import http.client
import json
import socket
import ssl
from typing import Any

import flet as ft

from src.labels import label
from src.storage import (
    clear_pc_fingerprint,
    read_last_host,
    read_pc_fingerprint,
    write_last_host,
    write_pc_fingerprint,
    write_token,
)
from src.views.glass import BRAND_TEAL

DEFAULT_PORT = "8443"
CLAIM_PATH = "/api/v1/pairing/claim"
_ERROR_LABELS = {
    "PAIR_CODE_EXPIRED": "pair.error.expired",
    "PAIR_CODE_USED": "pair.error.used",
    "PAIR_UNREACHABLE": "pair.error.unreachable",
    "PAIR_CERT_CHANGED": "pair.error.cert_changed",
}


def normalize_host(value: str) -> str:
    value = (value or "").strip()
    if "://" in value:
        value = value.split("://", 1)[1]
    value = value.split("/", 1)[0].strip()
    if ":" in value and not value.startswith("["):
        value = value.split(":", 1)[0]
    return value


def is_valid_code(value: str) -> bool:
    return len(value) == 6 and value.isdigit()


def format_fingerprint(value: str) -> str:
    """Group a hex fingerprint in fours for comparing with the PC screen."""
    text = (value or "").strip().lower()
    return " ".join(text[i : i + 4] for i in range(0, len(text), 4)).upper()


def _peer_fingerprint(sock) -> str:
    der = sock.getpeercert(binary_form=True)
    return hashlib.sha256(der).hexdigest()


def fetch_fingerprint(host: str, port: str | int) -> str:
    """Read the PC certificate fingerprint from a new TLS connection."""
    try:
        context = ssl._create_unverified_context()
        with socket.create_connection((host, int(port)), timeout=10) as raw:
            with context.wrap_socket(raw, server_hostname=host) as tls:
                return _peer_fingerprint(tls)
    except (OSError, ssl.SSLError, ValueError) as exc:
        raise RuntimeError("PAIR_UNREACHABLE") from exc


def claim_device(
    host: str,
    port: Any,
    code: str,
    device_name: str = "Phone",
    expected_fingerprint: str | None = None,
) -> dict:
    """Claim a pairing code over HTTPS and check the PC certificate fingerprint."""
    host = normalize_host(host)
    port = int(str(port).strip() or DEFAULT_PORT)
    payload = json.dumps({"code": code, "device_name": device_name}).encode("utf-8")
    # The PC certificate is self-signed, so it cannot be checked by a CA.
    # The fingerprint is checked here instead (pinned or learned on first pairing).
    context = ssl._create_unverified_context()
    conn = http.client.HTTPSConnection(host, port, timeout=10, context=context)
    try:
        conn.connect()
        fingerprint = _peer_fingerprint(conn.sock)
        if expected_fingerprint is not None and fingerprint != expected_fingerprint:
            raise RuntimeError("PAIR_CERT_CHANGED")
        conn.request(
            "POST",
            CLAIM_PATH,
            body=payload,
            headers={"Content-Type": "application/json"},
        )
        response = conn.getresponse()
        body = response.read()
    except RuntimeError:
        raise
    except (OSError, ssl.SSLError, http.client.HTTPException, ValueError) as exc:
        raise RuntimeError("PAIR_UNREACHABLE") from exc
    finally:
        conn.close()

    try:
        data = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        data = {}
    if response.status >= 400:
        error = data.get("error", {}) if isinstance(data, dict) else {}
        raise RuntimeError(error.get("code", "PAIR_CODE_INVALID"))
    return data


def build_pairing_view(page: ft.Page, state: dict, show) -> ft.Control:
    lang = state.get("lang", "ne")
    data_dir = state.get("data_dir")

    host_field = ft.TextField(
        label=label(lang, "pair.host"),
        hint_text="192.168.1.23",
        value=read_last_host(data_dir) or "",
    )
    port_field = ft.TextField(label=label(lang, "pair.port"), value=DEFAULT_PORT)
    code_field = ft.TextField(label=label(lang, "pair.code"))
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
            write_pc_fingerprint(data_dir, fingerprint)
        state["notice"] = label(lang, "pair.success")
        state["view"] = "welcome"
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
        if saved and saved != fingerprint:
            show_error("pair.error.cert_changed")
            reset_button.visible = True
            page.update()
            return
        pending.update(host=host, port=port, code=code, fingerprint=fingerprint)
        if saved == fingerprint:
            finish_pair(**pending)
            return
        # First pairing with this PC: compare the fingerprint with the PC screen.
        trust_code.value = format_fingerprint(fingerprint)
        trust_box.visible = True
        page.update()

    def reset_trust(e=None):
        if data_dir:
            clear_pc_fingerprint(data_dir)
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
