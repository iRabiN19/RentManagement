"""First-run owner setup screen."""

import re

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.widgets import card, centered
from src.labels import error_message, label
from src.state import AppState

USERNAME_RE = re.compile(r"^[a-z0-9_]{3,30}$")


def build_setup_view(page: ft.Page, state: AppState, show) -> ft.Control:
    username = ft.TextField(
        label=label("setup.username"), helper=label("setup.username_hint"),
        width=360, autofocus=True,
    )
    display_name = ft.TextField(label=label("setup.display_name"), width=360)
    password = ft.TextField(label=label("setup.password"), password=True, width=360)
    confirm = ft.TextField(label=label("setup.confirm"), password=True, width=360)
    error = ft.Text("", color=ft.Colors.ERROR)
    button = ft.Button(content=label("setup.submit"))
    back = ft.TextButton(
        content=label("setup.back_to_login"), on_click=lambda e: show("login")
    )

    def set_busy(busy: bool) -> None:
        button.disabled = busy
        button.content = label("common.please_wait") if busy else label("setup.submit")

    def do_setup(uname: str, dname: str, pw: str) -> None:
        client = ApiClient(state.base_url)
        try:
            client.setup_owner(uname, dname, pw)
            session = client.login(uname, pw)
        except ApiError as exc:
            error.value = error_message(exc.code, exc.params)
            set_busy(False)
            page.update()
            return
        except ApiUnreachable:
            error.value = label("startup.unreachable")
            set_busy(False)
            page.update()
            return
        finally:
            client.close()
        state.set_session(session["token"], session["user"])
        show("shell")

    def on_submit(e) -> None:
        uname = (username.value or "").strip()
        dname = (display_name.value or "").strip()
        pw = password.value or ""
        if not USERNAME_RE.match(uname):
            error.value = label("setup.error.username")
        elif not dname:
            error.value = label("setup.error.display_name")
        elif len(pw) < 8:
            error.value = label("setup.error.password")
        elif pw != (confirm.value or ""):
            error.value = label("setup.error.confirm")
        else:
            error.value = ""
            set_busy(True)
            page.update()
            page.run_thread(do_setup, uname, dname, pw)
            return
        page.update()

    button.on_click = on_submit
    form = ft.Column(
        [
            ft.Text(label("setup.heading"), size=24, weight=ft.FontWeight.BOLD),
            username,
            display_name,
            password,
            confirm,
            error,
            button,
            back,
        ],
        spacing=12,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )
    return centered(card(form))
