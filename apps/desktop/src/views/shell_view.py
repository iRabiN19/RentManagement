"""Main shell: navigation rail, top bar and page content."""

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.labels import label
from src.state import AppState
from src.views.devices_view import build_devices_view
from src.views.placeholder_view import build_placeholder_view
from src.views.settings_view import build_settings_view

NAV_ITEMS = [
    ("dashboard", ft.Icons.DASHBOARD),
    ("properties", ft.Icons.APARTMENT),
    ("tenants", ft.Icons.PEOPLE),
    ("payments", ft.Icons.PAYMENT),
    ("reports", ft.Icons.BAR_CHART),
    ("devices", ft.Icons.PHONE_ANDROID),
    ("settings", ft.Icons.SETTINGS),
]


def build_shell_view(page: ft.Page, state: AppState, show) -> ft.Control:
    title = ft.Text(label("nav.dashboard"), size=22, weight=ft.FontWeight.BOLD)
    content = ft.Column(controls=[], expand=True, scroll=ft.ScrollMode.AUTO, spacing=12)

    def page_control(index: int) -> ft.Control:
        if NAV_ITEMS[index][0] == "settings":
            return build_settings_view(page, state)
        if NAV_ITEMS[index][0] == "devices":
            return build_devices_view(page, state)
        return build_placeholder_view(NAV_ITEMS[index][0])

    def on_nav_change(e) -> None:
        index = int(e.control.selected_index)
        title.value = label(f"nav.{NAV_ITEMS[index][0]}")
        content.controls[:] = [page_control(index)]
        page.update()

    rail = ft.NavigationRail(
        selected_index=0,
        label_type=ft.NavigationRailLabelType.ALL,
        destinations=[
            ft.NavigationRailDestination(icon=icon, label=label(f"nav.{key}"))
            for key, icon in NAV_ITEMS
        ],
        on_change=on_nav_change,
    )

    def do_logout() -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            client.logout()
        except (ApiError, ApiUnreachable):
            pass
        finally:
            client.close()
        state.clear_session()
        show("login")

    top_bar = ft.Row(
        [
            title,
            ft.Container(expand=True),
            ft.Text(label("shell.logged_in", name=state.display_name)),
            ft.TextButton(content=label("nav.logout"), on_click=lambda e: page.run_thread(do_logout)),
        ],
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    content.controls.append(page_control(0))
    return ft.Row(
        [
            rail,
            ft.VerticalDivider(width=1),
            ft.Column([top_bar, content], expand=True, spacing=12),
        ],
        expand=True,
    )
