"""View switching: startup check, unreachable screen, setup, login and shell."""

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.labels import label
from src.state import AppState
from src.views.login_view import build_login_view
from src.views.settings_view import build_settings_view
from src.views.setup_view import build_setup_view
from src.views.shell_view import build_shell_view


def show(page: ft.Page, state: AppState, view_name: str) -> None:
    """Show exactly one view: setup, login or shell."""
    if view_name == "shell" and not state.token:
        view_name = "login"
    state.current_view = view_name
    go = lambda name: show(page, state, name)  # noqa: E731
    if view_name == "setup":
        control = build_setup_view(page, state, go)
    elif view_name == "shell":
        control = build_shell_view(page, state, go)
    else:
        control = build_login_view(page, state, go)
    page.controls.clear()
    page.add(control)
    page.update()


def show_unreachable(page: ft.Page, state: AppState) -> None:
    message = ft.Text(label("startup.unreachable"), size=16)
    retry = ft.Button(content=label("common.retry"), on_click=lambda e: start_app(page, state))
    page.controls.clear()
    page.add(
        ft.Container(
            content=ft.Column(
                [message, retry],
                spacing=16,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                tight=True,
            ),
            alignment=ft.Alignment.CENTER,
            expand=True,
        )
    )
    page.update()


def start_app(page: ft.Page, state: AppState) -> None:
    """Call GET /health off the UI thread, then show setup or login."""
    status = ft.Text(label("startup.checking"), size=16)
    page.controls.clear()
    page.add(
        ft.Container(
            content=ft.Column(
                [status], horizontal_alignment=ft.CrossAxisAlignment.CENTER, tight=True
            ),
            alignment=ft.Alignment.CENTER,
            expand=True,
        )
    )
    page.update()

    def check() -> None:
        client = ApiClient(state.base_url)
        try:
            health = client.health()
        except (ApiUnreachable, ApiError):
            show_unreachable(page, state)
            return
        finally:
            client.close()
        state.health = health
        show(page, state, "setup" if health.get("setup_required") else "login")

    page.run_thread(check)


__all__ = [
    "build_login_view",
    "build_settings_view",
    "build_setup_view",
    "build_shell_view",
    "show",
    "show_unreachable",
    "start_app",
]
