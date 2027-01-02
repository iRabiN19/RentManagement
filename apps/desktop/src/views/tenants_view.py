"""Tenants screen: search, status filter, add/edit/archive and open detail."""

from typing import Any

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.forms import confirm_dialog, error_text
from src.components.localized import loc_button, loc_field, loc_text, loc_text_button
from src.components.widgets import card
from src.labels import label
from src.state import AppState

TENANT_FIELDS = [
    ("full_name", "tenants.field.full_name"),
    ("phone", "tenants.field.phone"),
    ("alt_phone", "tenants.field.alt_phone"),
    ("id_type", "tenants.field.id_type"),
    ("id_number", "tenants.field.id_number"),
    ("address", "tenants.field.address"),
    ("emergency_name", "tenants.field.emergency_name"),
    ("emergency_phone", "tenants.field.emergency_phone"),
    ("notes", "tenants.field.notes"),
]


def build_tenants_view(page: ft.Page, state: AppState, go) -> ft.Control:
    body = ft.Column([ft.Text(label("common.loading"))], spacing=12)
    search = ft.TextField(label=label("tenants.search"), width=300)
    filter_field = ft.Dropdown(
        width=140,
        value="active",
        options=[
            ft.dropdown.Option(key="active", text=label("tenants.filter.active")),
            ft.dropdown.Option(key="former", text=label("tenants.filter.former")),
            ft.dropdown.Option(key="all", text=label("tenants.filter.all")),
        ],
    )
    status = ft.Text("")
    list_column = ft.Column(spacing=8)
    header = ft.Row(
        [
            ft.Text(label("tenants.col.name"), weight=ft.FontWeight.BOLD, expand=True),
            ft.Text(label("tenants.col.phone"), weight=ft.FontWeight.BOLD, width=150),
            ft.Text(label("tenants.col.unit"), weight=ft.FontWeight.BOLD, width=220),
            ft.Container(width=250),
        ]
    )
    root = ft.Column(
        [
            ft.Text(label("tenants.heading"), size=24, weight=ft.FontWeight.BOLD),
            ft.Row(
                [
                    search,
                    filter_field,
                    ft.Button(content=label("tenants.add"), on_click=lambda e: open_form(None)),
                    ft.Button(content=label("tenants.search"), on_click=lambda e: page.run_thread(load)),
                    status,
                ],
                spacing=10,
            ),
            body,
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )
    root_ref = root

    def set_status(message: str, ok: bool = False) -> None:
        status.value = message
        status.color = ft.Colors.PRIMARY if ok else ft.Colors.ERROR
        page.update()

    def load() -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            data = client.list_tenants(filter_field.value or "active", search.value or "")
        except ApiUnreachable:
            body.controls = [ft.Text(label("startup.unreachable"), color=ft.Colors.ERROR)]
            page.update()
            return
        except ApiError as exc:
            body.controls = [ft.Text(error_text(exc.code, exc.params), color=ft.Colors.ERROR)]
            page.update()
            return
        finally:
            client.close()
        list_column.controls.clear()
        items = data.get("items", [])
        if not items:
            list_column.controls.append(ft.Text(label("tenants.empty")))
        for tenant in items:
            unit_text = tenant.get("current_unit") or "-"
            if tenant.get("is_former"):
                unit_text = label("tenants.former_badge")
            list_column.controls.append(
                card(
                    ft.Row(
                        [
                            ft.Text(tenant["full_name"], weight=ft.FontWeight.W_600, expand=True),
                            ft.Text(str(tenant.get("phone") or "-"), width=150),
                            ft.Text(unit_text, width=220),
                            ft.Row(
                                [
                                    ft.TextButton(
                                        content=label("properties.open"),
                                        on_click=lambda e, t=tenant: go("tenant_detail", tenant_id=t["id"]),
                                    ),
                                    ft.TextButton(
                                        content=label("tenants.edit"),
                                        disabled=bool(tenant.get("is_former")),
                                        on_click=lambda e, t=tenant: open_form(tenant),
                                    ),
                                    ft.TextButton(
                                        content=label("tenants.archive"),
                                        disabled=bool(tenant.get("is_former")),
                                        on_click=lambda e, t=tenant: ask_archive(t),
                                    ),
                                ],
                                spacing=0,
                            ),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    )
                )
            )
        body.controls = [header, list_column]
        page.update()

    def save(payload: dict[str, Any], tenant_id: int | None, form_status: ft.Text, button: ft.Button) -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            if tenant_id is None:
                client.create_tenant(payload)
            else:
                client.update_tenant(tenant_id, payload)
        except ApiError as exc:
            form_status.value = error_text(exc.code, exc.params)
            button.disabled = False
            button.content = label("properties.save")
            page.update()
            return
        except ApiUnreachable:
            form_status.value = label("startup.unreachable")
            button.disabled = False
            button.content = label("properties.save")
            page.update()
            return
        finally:
            client.close()
        page.pop_dialog()
        load()

    def open_form(tenant: dict[str, Any] | None) -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            full = client.get_tenant(tenant["id"]) if tenant else {}
        except (ApiError, ApiUnreachable):
            full = tenant or {}
        finally:
            client.close()
        fields: dict[str, ft.TextField] = {}
        for key, text_key in TENANT_FIELDS:
            fields[key] = loc_field(
                text_key,
                value=str(full.get(key) or ""),
                width=420,
                multiline=key in ("address", "notes"),
            )
        form_status = ft.Text("", color=ft.Colors.ERROR)
        save_button = loc_button("properties.save")

        def on_save(e) -> None:
            clean = (fields["full_name"].value or "").strip()
            if not clean:
                fields["full_name"].error = "Enter a full name"
                page.update()
                return
            fields["full_name"].error = None
            payload = {key: ((fields[key].value or "").strip() or None) for key, _ in TENANT_FIELDS}
            payload["full_name"] = clean
            save_button.disabled = True
            form_status.value = ""
            page.update()
            page.run_thread(save, payload, (tenant or {}).get("id"), form_status, save_button)

        save_button.on_click = on_save
        page.show_dialog(
            ft.AlertDialog(
                title=loc_text(render=lambda: label("tenants.form.title_edit" if tenant else "tenants.form.title_add")),
                content=ft.Column(list(fields.values()) + [form_status], tight=True, spacing=10, scroll=ft.ScrollMode.AUTO),
                actions=[
                    loc_text_button("properties.cancel", on_click=lambda e: page.pop_dialog()),
                    save_button,
                ],
            )
        )

    def do_archive(tenant: dict[str, Any]) -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            client.archive_tenant(tenant["id"])
        except ApiError as exc:
            set_status(error_text(exc.code, exc.params))
            return
        except ApiUnreachable:
            set_status(label("startup.unreachable"))
            return
        finally:
            client.close()
        set_status(label("tenants.archived_ok"), ok=True)
        load()

    def ask_archive(tenant: dict[str, Any]) -> None:
        page.show_dialog(
            confirm_dialog(
                page,
                "tenants.archive.title",
                "tenants.archive.body",
                "properties.archive_yes",
                "properties.cancel",
                lambda: page.run_thread(do_archive, tenant),
            )
        )

    filter_field.on_change = lambda e: page.run_thread(load)
    page.run_thread(load)
    return root_ref
