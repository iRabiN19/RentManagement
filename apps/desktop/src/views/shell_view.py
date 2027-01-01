"""Main shell: navigation rail, top bar and page content."""

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.labels import label
from src.state import AppState
from src.views.agreement_detail_view import build_agreement_detail_view
from src.views.dashboard_view import build_dashboard_view
from src.views.reports_view import build_reports_view
from src.views.devices_view import build_devices_view
from src.views.dues_view import build_dues_view
from src.views.legacy_ledger_view import build_legacy_ledger_view
from src.views.payments_view import build_payments_view
from src.views.placeholder_view import build_placeholder_view
from src.views.properties_view import build_properties_view
from src.views.property_detail_view import build_property_detail_view
from src.views.settings_view import build_settings_view
from src.views.start_agreement_view import build_start_agreement_view
from src.views.tenant_detail_view import build_tenant_detail_view
from src.views.tenants_view import build_tenants_view

NAV_ITEMS = [
    ("dashboard", ft.Icons.DASHBOARD),
    ("properties", ft.Icons.APARTMENT),
    ("tenants", ft.Icons.PEOPLE),
    ("dues", ft.Icons.RECEIPT_LONG),
    ("legacy", ft.Icons.FACT_CHECK),
    ("payments", ft.Icons.PAYMENT),
    ("reports", ft.Icons.BAR_CHART),
    ("devices", ft.Icons.PHONE_ANDROID),
    ("settings", ft.Icons.SETTINGS),
]


def build_shell_view(page: ft.Page, state: AppState, show) -> ft.Control:
    title = ft.Text(label("nav.dashboard"), size=22, weight=ft.FontWeight.BOLD)
    content = ft.Column(controls=[], expand=True, scroll=ft.ScrollMode.AUTO, spacing=12)

    def navigate(view: str, **params) -> None:
        if view == "properties":
            title.value = label("nav.properties")
            control = build_properties_view(page, state, navigate)
        elif view == "property_detail":
            title.value = label("properties.detail.title")
            control = build_property_detail_view(page, state, navigate, params["property_id"])
        elif view == "tenants":
            title.value = label("nav.tenants")
            control = build_tenants_view(page, state, navigate)
        elif view == "tenant_detail":
            title.value = label("tenants.detail.title")
            control = build_tenant_detail_view(page, state, navigate, params["tenant_id"])
        elif view == "start_agreement":
            title.value = label("start.heading")
            control = build_start_agreement_view(
                page,
                state,
                navigate,
                unit_id=params.get("unit_id"),
                tenant_id=params.get("tenant_id"),
                back_property=params.get("back_property"),
            )
        elif view == "agreement_detail":
            title.value = label("agreements.detail.title")
            control = build_agreement_detail_view(
                page,
                state,
                navigate,
                params["agreement_id"],
                tenant_id=params.get("tenant_id"),
                back_property=params.get("back_property"),
            )
        else:
            title.value = label(f"nav.{view}")
            control = build_placeholder_view(view)
        content.controls[:] = [control]
        page.update()

    def page_control(index: int) -> ft.Control:
        key = NAV_ITEMS[index][0]
        if key == "settings":
            return build_settings_view(page, state)
        if key == "devices":
            return build_devices_view(page, state)
        if key == "dashboard":
            return build_dashboard_view(page, state, navigate)
        if key == "properties":
            return build_properties_view(page, state, navigate)
        if key == "tenants":
            return build_tenants_view(page, state, navigate)
        if key == "dues":
            return build_dues_view(page, state, navigate)
        if key == "legacy":
            return build_legacy_ledger_view(page, state)
        if key == "payments":
            return build_payments_view(page, state)
        if key == "reports":
            return build_reports_view(page, state, navigate)
        return build_placeholder_view(key)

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
