"""Main shell: navigation rail, top bar and page content."""

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.localized import refresh_open_dialog_labels
from src.labels import get_language, label, set_language
from src.state import AppState
from src.views.agreement_detail_view import build_agreement_detail_view
from src.views.dashboard_view import build_dashboard_view
from src.views.devices_view import build_devices_view
from src.views.reports_view import build_reports_view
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
    title = ft.Text("", size=22, weight=ft.FontWeight.BOLD)
    content = ft.Column(controls=[], expand=True, scroll=ft.ScrollMode.AUTO, spacing=12)

    current = {"title_key": "nav.dashboard", "builder": None}

    def build_content_for_index(index: int) -> ft.Control:
        key = NAV_ITEMS[index][0]
        if key == "settings":
            return build_settings_view(page, state, on_language_change=refresh_language)
        if key == "devices":
            return build_devices_view(page, state)
        if key == "dashboard":
            return build_dashboard_view(page, state)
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
            return build_reports_view(page, state)
        return build_placeholder_view(key)

    def language_button_label() -> str:
        return label("language.english") if get_language() == "ne" else label("language.nepali")

    def refresh_language() -> None:
        for index, (key, _icon) in enumerate(NAV_ITEMS):
            rail.destinations[index].label = label(f"nav.{key}")
        title.value = label(current["title_key"])
        logged_in_text.value = label("shell.logged_in", name=state.display_name)
        language_button.content = language_button_label()
        logout_button.content = label("nav.logout")
        if current["builder"] is not None:
            content.controls[:] = [current["builder"]()]
        refresh_open_dialog_labels(page)
        page.update()

    def navigate(view: str, **params) -> None:
        if view == "properties":
            current["title_key"] = "nav.properties"
            builder = lambda: build_properties_view(page, state, navigate)
        elif view == "property_detail":
            current["title_key"] = "properties.detail.title"
            _pid = params["property_id"]
            builder = lambda pid=_pid: build_property_detail_view(page, state, navigate, pid)
        elif view == "tenants":
            current["title_key"] = "nav.tenants"
            builder = lambda: build_tenants_view(page, state, navigate)
        elif view == "tenant_detail":
            current["title_key"] = "tenants.detail.title"
            _tid = params["tenant_id"]
            builder = lambda tid=_tid: build_tenant_detail_view(page, state, navigate, tid)
        elif view == "start_agreement":
            current["title_key"] = "start.heading"
            _unit_id = params.get("unit_id")
            _tenant_id = params.get("tenant_id")
            _back_property = params.get("back_property")
            builder = lambda: build_start_agreement_view(
                page,
                state,
                navigate,
                unit_id=_unit_id,
                tenant_id=_tenant_id,
                back_property=_back_property,
            )
        elif view == "agreement_detail":
            current["title_key"] = "agreements.detail.title"
            _aid = params["agreement_id"]
            _tenant_id = params.get("tenant_id")
            _back_property = params.get("back_property")
            builder = lambda: build_agreement_detail_view(
                page,
                state,
                navigate,
                _aid,
                tenant_id=_tenant_id,
                back_property=_back_property,
            )
        else:
            current["title_key"] = f"nav.{view}"
            builder = lambda view=view: build_placeholder_view(view)
        current["builder"] = builder
        title.value = label(current["title_key"])
        content.controls[:] = [builder()]
        page.update()

    def on_nav_change(e) -> None:
        index = int(e.control.selected_index)
        key = NAV_ITEMS[index][0]
        current["title_key"] = f"nav.{key}"
        current["builder"] = lambda index=index: build_content_for_index(index)
        title.value = label(current["title_key"])
        content.controls[:] = [build_content_for_index(index)]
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

    logged_in_text = ft.Text(label("shell.logged_in", name=state.display_name))

    def on_language_toggle(e) -> None:
        new_lang = "en" if get_language() == "ne" else "ne"
        set_language(new_lang)
        state.settings = {**(state.settings or {}), "language": new_lang}
        refresh_language()

        def save() -> None:
            client = ApiClient(state.base_url, state.token)
            try:
                state.settings = client.update_settings({"language": new_lang})
            except (ApiError, ApiUnreachable):
                pass
            finally:
                client.close()

        page.run_thread(save)

    language_button = ft.TextButton(
        content=language_button_label(), on_click=on_language_toggle
    )
    logout_button = ft.TextButton(content=label("nav.logout"), on_click=lambda e: page.run_thread(do_logout))
    top_bar = ft.Row(
        [
            title,
            ft.Container(expand=True),
            logged_in_text,
            language_button,
            logout_button,
        ],
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    # Initial view
    current["title_key"] = "nav.dashboard"
    current["builder"] = lambda: build_content_for_index(0)
    title.value = label(current["title_key"])
    content.controls.append(build_content_for_index(0))

    return ft.Row(
        [
            rail,
            ft.VerticalDivider(width=1),
            ft.Column([top_bar, content], expand=True, spacing=12),
        ],
        expand=True,
    )
