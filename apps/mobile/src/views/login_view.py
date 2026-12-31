"""Phone login: log in with the paired device token, then read the signed-in user."""

from __future__ import annotations

from typing import Any

import flet as ft

from src.labels import label
from src.pc_client import paired_request
from src.storage import read_last_host, write_session_token, read_session_token, delete_session_token
from src.views.glass import BRAND_TEAL, TEXT_DARK, TEXT_MUTED, glass_panel

LOGIN_PATH = "/api/v1/auth/login"
ME_PATH = "/api/v1/auth/me"

_ERROR_LABELS = {
    "INVALID_CREDENTIALS": "login.error.credentials",
    "RATE_LIMITED": "login.error.rate_limited",
    "USER_DISABLED": "login.error.disabled",
    "NOT_AUTHENTICATED": "login.error.session",
    "SESSION_EXPIRED": "login.error.session",
    "DEVICE_REVOKED": "login.error.revoked",
    "NOT_PAIRED": "login.error.not_paired",
    "PAIR_CERT_CHANGED": "login.error.cert_changed",
    "PAIR_UNREACHABLE": "login.error.unreachable",
}


def login_phone(data_dir: str, username: str, password: str) -> dict[str, Any]:
    """Log in with the saved device token, save the session, then call /auth/me."""
    session = paired_request(
        data_dir, "POST", LOGIN_PATH, {"username": username, "password": password}
    )
    session_token = session.get("token")
    if not session_token:
        raise RuntimeError("REQUEST_FAILED")
    write_session_token(data_dir, session_token)
    me = paired_request(data_dir, "GET", ME_PATH, session_token=session_token)
    return {"token": session_token, "user": me.get("user", session.get("user", {}))}


def logout_phone(data_dir: str) -> None:
    """End the saved phone session on the PC and delete it from the phone."""
    session_token = read_session_token(data_dir)
    if session_token:
        try:
            paired_request(data_dir, "POST", "/api/v1/auth/logout", session_token=session_token)
        except RuntimeError:
            pass
    delete_session_token(data_dir)


def current_user_phone(data_dir: str) -> dict[str, Any] | None:
    """Read the signed-in user with the saved device token and session; None if not signed in."""
    session_token = read_session_token(data_dir)
    if not session_token:
        return None
    me = paired_request(data_dir, "GET", ME_PATH, session_token=session_token)
    return me.get("user", {})


def error_label_key(code: str) -> str:
    return _ERROR_LABELS.get(code, "login.error.generic")


def build_login_view(page: ft.Page, state: dict, show, on_signed_in=None) -> ft.Control:
    lang = state.get("lang", "ne")
    data_dir = state.get("data_dir")
    host = read_last_host(data_dir) or "-"
    username_field = ft.TextField(label=label(lang, "login.username"))
    password_field = ft.TextField(label=label(lang, "login.password"), password=True)
    status_text = ft.Text("")
    signed_text = ft.Text("", color=TEXT_DARK, weight=ft.FontWeight.BOLD)
    login_button = ft.Button(content=label(lang, "login.submit"))
    logout_button = ft.TextButton(content=label(lang, "login.logout"), visible=False)

    def go_back(e=None):
        state["view"] = "welcome"
        show()

    def set_busy(busy: bool) -> None:
        login_button.disabled = busy
        login_button.content = label(lang, "common.please_wait" if busy else "login.submit")
        page.update()

    def show_error(code: str) -> None:
        status_text.value = label(lang, error_label_key(code))
        status_text.color = ft.Colors.ERROR
        page.update()

    def show_signed_in(user: dict[str, Any]) -> None:
        state["user"] = user
        if on_signed_in is not None:
            on_signed_in(user)
        signed_text.value = label(lang, "login.signed_in", name=user.get("display_name") or user.get("username") or "-")
        status_text.value = label(lang, "login.verified")
        status_text.color = BRAND_TEAL
        logout_button.visible = True
        page.update()

    def do_login(uname: str, pw: str) -> None:
        if not data_dir:
            show_error("NOT_PAIRED")
            set_busy(False)
            return
        try:
            result = login_phone(data_dir, uname, pw)
        except RuntimeError as exc:
            show_error(str(exc))
            set_busy(False)
            return
        state["session_token"] = result["token"]
        show_signed_in(result["user"])
        set_busy(False)

    def do_logout() -> None:
        if data_dir:
            logout_phone(data_dir)
        state.pop("session_token", None)
        state.pop("user", None)
        signed_text.value = ""
        status_text.value = label(lang, "login.logged_out")
        status_text.color = TEXT_MUTED
        logout_button.visible = False
        page.update()

    def on_login(e=None) -> None:
        uname = (username_field.value or "").strip().lower()
        pw = password_field.value or ""
        status_text.value = ""
        if not uname or not pw:
            status_text.value = label(lang, "login.error.empty")
            status_text.color = ft.Colors.ERROR
            page.update()
            return
        set_busy(True)
        page.run_thread(do_login, uname, pw)

    login_button.on_click = on_login
    password_field.on_submit = on_login
    logout_button.on_click = lambda e: page.run_thread(do_logout)

    def check_saved() -> None:
        if not data_dir:
            return
        try:
            user = current_user_phone(data_dir)
        except RuntimeError as exc:
            code = str(exc)
            if code in ("NOT_PAIRED", "DEVICE_REVOKED", "PAIR_CERT_CHANGED", "NOT_AUTHENTICATED", "SESSION_EXPIRED"):
                if code in ("NOT_AUTHENTICATED", "SESSION_EXPIRED"):
                    delete_session_token(data_dir)
                return
            return
        if user:
            state["session_token"] = read_session_token(data_dir)
            show_signed_in(user)

    page.run_thread(check_saved)

    return ft.Column(
        [
            ft.Row(
                [
                    ft.Text(label(lang, "login.title"), size=22, weight=ft.FontWeight.BOLD, color=TEXT_DARK),
                    ft.TextButton(content=label(lang, "login.back"), on_click=go_back),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            ft.Text(label(lang, "login.pc", host=host), size=13, color=TEXT_MUTED),
            glass_panel(
                ft.Column(
                    [
                        ft.Text(label(lang, "login.instruction"), size=13, color=TEXT_MUTED),
                        username_field,
                        password_field,
                        login_button,
                        logout_button,
                        signed_text,
                        status_text,
                    ],
                    spacing=12,
                )
            ),
        ],
        spacing=14,
        scroll=ft.ScrollMode.AUTO,
    )
