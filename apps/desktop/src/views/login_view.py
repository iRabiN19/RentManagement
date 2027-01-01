"""Login screen."""

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.widgets import card, centered
from src.labels import error_message, label, set_language
from src.state import AppState


def build_login_view(page: ft.Page, state: AppState, show) -> ft.Control:
    username = ft.TextField(label=label("login.username"), width=360, autofocus=True)
    password = ft.TextField(label=label("login.password"), password=True, width=360)
    error = ft.Text("", color=ft.Colors.ERROR)
    button = ft.Button(content=label("login.submit"))

    def set_busy(busy: bool) -> None:
        button.disabled = busy
        button.content = label("common.please_wait") if busy else label("login.submit")

    def do_login(uname: str, pw: str) -> None:
        client = ApiClient(state.base_url)
        try:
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
        settings_client = ApiClient(state.base_url, state.token)
        try:
            settings = settings_client.get_settings()
            state.settings = settings
            set_language(str(settings.get("language", "ne")))
        except (ApiError, ApiUnreachable):
            pass
        finally:
            settings_client.close()
        show("shell")

    def on_login(e) -> None:
        uname = (username.value or "").strip()
        pw = password.value or ""
        error.value = ""
        set_busy(True)
        page.update()
        page.run_thread(do_login, uname, pw)

    button.on_click = on_login
    password.on_submit = on_login
    form = ft.Column(
        [
            ft.Text(label("login.heading"), size=24, weight=ft.FontWeight.BOLD),
            username,
            password,
            error,
            button,
        ],
        spacing=12,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )
    return centered(card(form))
