"""Agreement detail: facts, charges, opening line, terminate dialog and placeholders."""

from datetime import date
from typing import Any

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.forms import error_text, money_text, parse_date
from src.components.widgets import card
from src.labels import label
from src.state import AppState


def build_agreement_detail_view(page: ft.Page, state: AppState, go, agreement_id: int) -> ft.Control:
    body = ft.Column([ft.Text(label("common.loading"))], spacing=12)
    status = ft.Text("")
    root = ft.Column(
        [
            ft.Row(
                [
                    ft.TextButton(content=label("properties.back"), on_click=lambda e: go("properties")),
                    ft.Text(label("agreements.detail.title"), size=22, weight=ft.FontWeight.BOLD),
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
            agreement = client.get_agreement(agreement_id)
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
        render(agreement)
        page.update()

    def render(agreement: dict[str, Any]) -> None:
        tenant = agreement.get("tenant") or {}
        unit = agreement.get("unit") or {}
        prop = agreement.get("property") or {}
        active = agreement.get("status") == "active"
        title = (
            f"{label('agreements.detail.title')} — {tenant.get('full_name', '')} · "
            f"{unit.get('label', '')}"
        )
        electricity_line = (
            label(
                "agreements.charge.electricity_on",
                reading=money_text(agreement.get("electricity_start_reading")),
            )
            if agreement.get("electricity_enabled")
            else label("agreements.charge.electricity_off")
        )
        water_line = (
            label("agreements.charge.water_on", amount=money_text(agreement.get("water_amount")))
            if agreement.get("water_enabled")
            else label("agreements.charge.water_off")
        )
        waste_line = (
            label("agreements.charge.waste_on", amount=money_text(agreement.get("waste_amount")))
            if agreement.get("waste_enabled")
            else label("agreements.charge.waste_off")
        )
        direction = agreement.get("opening_direction")
        if direction == "owes":
            opening_line = label("agreements.opening.owes", amount=money_text(agreement.get("opening_amount")))
        elif direction == "credit":
            opening_line = label("agreements.opening.credit", amount=money_text(agreement.get("opening_amount")))
        else:
            opening_line = label("agreements.opening.none")

        facts = [
            ft.Text(title, size=20, weight=ft.FontWeight.BOLD),
            ft.Text(f"{label('agreements.field.property')}: {prop.get('name', '-')}"),
            ft.Text(
                f"{label('agreements.field.status')}: "
                + label("agreements.status.active" if active else "agreements.status.terminated")
            ),
            ft.Text(f"{label('agreements.field.start')}: {agreement.get('start_date_ad')}"),
        ]
        if agreement.get("end_date_ad"):
            facts.append(ft.Text(f"{label('agreements.field.end')}: {agreement.get('end_date_ad')}"))
        if agreement.get("end_reason"):
            facts.append(ft.Text(f"{label('agreements.end_reason')}: {agreement.get('end_reason')}"))
        facts.extend(
            [
                ft.Text(label("agreements.field.due_day", day=agreement.get("due_day_bs"))),
                ft.Text(f"{label('agreements.field.rent')}: {money_text(agreement.get('monthly_rent'))}"),
                ft.Text(f"{label('agreements.field.deposit')}: {money_text(agreement.get('deposit_amount'))}"),
                ft.Text(label("agreements.field.charges"), weight=ft.FontWeight.W_600),
                ft.Text(electricity_line),
                ft.Text(water_line),
                ft.Text(waste_line),
                ft.Text(label("agreements.field.opening"), weight=ft.FontWeight.W_600),
                ft.Text(opening_line),
                ft.Text(
                    f"{label('agreements.field.created_by')}: "
                    f"{agreement.get('created_by_name') or label('common.value_unknown')}"
                ),
            ]
        )
        controls: list[ft.Control] = [card(ft.Column(facts, spacing=6))]
        if active:
            controls.append(
                ft.Row(
                    [ft.Button(content=label("agreements.terminate"), on_click=lambda e: open_terminate())]
                )
            )
        controls.extend(
            [
                card(ft.Text(label("agreements.placeholders.dues"))),
                card(ft.Text(label("agreements.placeholders.rent_changes"))),
            ]
        )
        body.controls = controls

    def do_terminate(end_value: str, reason: str, form_status: ft.Text, button: ft.Button) -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            client.terminate_agreement(agreement_id, end_value, reason or None)
        except ApiError as exc:
            form_status.value = error_text(exc.code, exc.params)
            button.disabled = False
            button.content = label("agreements.terminate.confirm")
            page.update()
            return
        except ApiUnreachable:
            form_status.value = label("startup.unreachable")
            button.disabled = False
            button.content = label("agreements.terminate.confirm")
            page.update()
            return
        finally:
            client.close()
        page.pop_dialog()
        set_status(label("agreements.terminated_ok"), ok=True)
        load()

    def open_terminate() -> None:
        end_field = ft.TextField(
            label=label("agreements.terminate.end_date"), width=260, value=date.today().isoformat()
        )
        reason_field = ft.TextField(label=label("agreements.terminate.reason"), width=360)
        form_status = ft.Text("", color=ft.Colors.ERROR)
        button = ft.Button(content=label("agreements.terminate.confirm"))

        def on_confirm(e) -> None:
            end_value = parse_date(end_field.value)
            if end_value is None:
                end_field.error = label("start.date_error")
                page.update()
                return
            end_field.error = None
            button.disabled = True
            button.content = label("common.please_wait")
            form_status.value = ""
            page.update()
            page.run_thread(do_terminate, end_value, (reason_field.value or "").strip(), form_status, button)

        button.on_click = on_confirm
        page.show_dialog(
            ft.AlertDialog(
                title=ft.Text(label("agreements.terminate.title")),
                content=ft.Column([end_field, reason_field, form_status], tight=True, spacing=10),
                actions=[
                    ft.TextButton(content=label("agreements.terminate.cancel"), on_click=lambda e: page.pop_dialog()),
                    button,
                ],
            )
        )

    page.run_thread(load)
    return root
