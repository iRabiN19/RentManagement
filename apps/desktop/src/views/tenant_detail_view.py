"""Tenant detail: profile, current agreement card, start/view agreement, archive."""

from typing import Any

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.forms import confirm_dialog, error_text, money_text
from src.components.localized import loc_button, loc_field, loc_text, loc_text_button
from src.components.widgets import card
from src.labels import label
from src.state import AppState


def build_tenant_detail_view(page: ft.Page, state: AppState, go, tenant_id: int) -> ft.Control:
    body = ft.Column([ft.Text(label("common.loading"))], spacing=12)
    status = ft.Text("")
    root = ft.Column(
        [
            ft.Row(
                [
                    ft.TextButton(content=label("properties.back"), on_click=lambda e: go("tenants")),
                    ft.Text(label("tenants.detail.title"), size=22, weight=ft.FontWeight.BOLD),
                ]
            ),
            status,
            body,
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    def set_status(message: str, ok: bool = False) -> None:
        status.value = message
        status.color = ft.Colors.PRIMARY if ok else ft.Colors.ERROR
        page.update()

    def load() -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            tenant = client.get_tenant(tenant_id)
        except ApiError as exc:
            body.controls = [ft.Text(error_text(exc.code, exc.params), color=ft.Colors.ERROR)]
            page.update()
            return
        except ApiUnreachable:
            body.controls = [ft.Text(label("startup.unreachable"), color=ft.Colors.ERROR)]
            page.update()
            return
        finally:
            client.close()
        render(tenant)
        page.update()

    def render(tenant: dict[str, Any]) -> None:
        agreement = tenant.get("current_agreement")
        rows = [
            ft.Text(tenant["full_name"], size=20, weight=ft.FontWeight.BOLD),
            ft.Text(f"{label('tenants.field.phone')}: {tenant.get('phone') or '-'}"),
            ft.Text(f"{label('tenants.field.alt_phone')}: {tenant.get('alt_phone') or '-'}"),
            ft.Text(f"{label('tenants.field.address')}: {tenant.get('address') or '-'}"),
            ft.Text(f"{label('tenants.field.id_type')}: {tenant.get('id_type') or '-'}"),
            ft.Text(f"{label('tenants.field.id_number')}: {tenant.get('id_number') or '-'}"),
            ft.Text(f"{label('tenants.field.emergency_name')}: {tenant.get('emergency_name') or '-'}"),
            ft.Text(f"{label('tenants.field.emergency_phone')}: {tenant.get('emergency_phone') or '-'}"),
            ft.Text(f"{label('tenants.field.notes')}: {tenant.get('notes') or '-'}"),
        ]
        if tenant.get("is_former"):
            rows.append(ft.Text(label("tenants.former_yes"), color=ft.Colors.ERROR))
        profile = card(ft.Column(rows, spacing=6))

        actions = [
            ft.Button(
                content=label("tenants.edit"),
                disabled=bool(tenant.get("is_former")),
                on_click=lambda e: open_form(tenant),
            ),
            ft.Button(
                content=label("tenants.archive"),
                disabled=bool(tenant.get("is_former")),
                on_click=lambda e: ask_archive(tenant),
            ),
        ]
        if agreement:
            actions.append(
                ft.Button(
                    content=label("tenants.view_agreement"),
                    on_click=lambda e: go(
                        "agreement_detail",
                        agreement_id=agreement["agreement_id"],
                        tenant_id=tenant_id,
                    ),
                )
            )
        else:
            actions.append(
                ft.Button(
                    content=label("tenants.start_agreement"),
                    disabled=bool(tenant.get("is_former")),
                    on_click=lambda e: go("start_agreement", unit_id=None, tenant_id=tenant_id, back_property=None),
                )
            )

        if agreement:
            charge_lines = [
                ft.Text(
                    label(
                        "agreements.charge.electricity_on",
                        reading=money_text(agreement.get("electricity_start_reading")),
                    )
                    if agreement.get("electricity_enabled")
                    else label("agreements.charge.electricity_off")
                ),
                ft.Text(
                    label("agreements.charge.water_on", amount=money_text(agreement.get("water_amount")))
                    if agreement.get("water_enabled")
                    else label("agreements.charge.water_off")
                ),
                ft.Text(
                    label("agreements.charge.waste_on", amount=money_text(agreement.get("waste_amount")))
                    if agreement.get("waste_enabled")
                    else label("agreements.charge.waste_off")
                ),
            ]
            agreement_card = card(
                ft.Column(
                    [
                        ft.Text(label("tenants.current_agreement"), size=18, weight=ft.FontWeight.BOLD),
                        ft.Text(f"{agreement.get('unit_label')} — {agreement.get('property_name')}"),
                        ft.Text(f"{label('agreements.field.rent')}: {money_text(agreement.get('monthly_rent'))}"),
                        ft.Text(label("agreements.field.due_day", day=agreement.get("due_day_bs"))),
                        ft.Text(f"{label('agreements.field.deposit')}: {money_text(agreement.get('deposit_amount'))}"),
                        *charge_lines,
                        ft.Text(f"{label('agreements.field.start')}: {agreement.get('start_date_ad')}"),
                    ],
                    spacing=4,
                )
            )
        else:
            agreement_card = card(ft.Text(label("tenants.no_agreement")))

        body.controls = [profile, ft.Row(actions, spacing=10), agreement_card]

    def do_save(payload: dict[str, Any], fields: dict[str, ft.TextField], form_status: ft.Text, button: ft.Button) -> None:
        client = ApiClient(state.base_url, state.token)
        try:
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

    def open_form(tenant: dict[str, Any]) -> None:
        from src.views.tenants_view import TENANT_FIELDS

        fields = {
            key: loc_field(
                text_key,
                value=str(tenant.get(key) or ""),
                width=420,
                multiline=key in ("address", "notes"),
            )
            for key, text_key in TENANT_FIELDS
        }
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
            page.run_thread(do_save, payload, fields, form_status, save_button)

        save_button.on_click = on_save
        page.show_dialog(
            ft.AlertDialog(
                title=loc_text("tenants.form.title_edit"),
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

    page.run_thread(load)
    return root
