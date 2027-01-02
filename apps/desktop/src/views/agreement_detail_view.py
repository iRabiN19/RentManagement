"""Agreement detail: facts, charges, opening line, terminate dialog and placeholders."""

from datetime import date
from typing import Any

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.forms import error_text, money_text, parse_date
from src.components.localized import loc_button, loc_field, loc_text, loc_text_button
from src.components.widgets import card
from src.labels import label
from src.state import AppState
from src.views.dues_dialogs import (
    open_reading_dialog,
    open_rent_change_dialog,
    previous_reading,
)


def build_agreement_detail_view(
    page: ft.Page,
    state: AppState,
    go,
    agreement_id: int,
    tenant_id: int | None = None,
    back_property: int | None = None,
) -> ft.Control:
    def go_back(e=None) -> None:
        if back_property is not None:
            go("property_detail", property_id=back_property)
        elif tenant_id is not None:
            go("tenant_detail", tenant_id=tenant_id)
        else:
            go("properties")
    body = ft.Column([ft.Text(label("common.loading"))], spacing=12)
    status = ft.Text("")
    root = ft.Column(
        [
            ft.Row(
                [
                    ft.TextButton(content=label("properties.back"), on_click=go_back),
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
            ledger = client.get_ledger(agreement_id)
            calendar = client.get_today_calendar()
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
        render(agreement, ledger, calendar["bs"]["year"], calendar["bs"]["month"])
        page.update()

    def refresh() -> None:
        page.run_thread(load)

    def enter_reading(row: dict[str, Any], agreement: dict[str, Any]) -> None:
        def fetch() -> None:
            client = ApiClient(state.base_url, state.token)
            try:
                readings = client.list_readings(agreement_id)["items"]
                settings = client.get_settings()
                previous = previous_reading(agreement, readings, row["bs_year"], row["bs_month"])
                rate = str(settings.get("electricity_rate_per_unit", "15"))
            except (ApiError, ApiUnreachable):
                return
            finally:
                client.close()
            open_reading_dialog(
                page, state, "dues.reading.title_enter", agreement_id,
                row["bs_year"], row["bs_month"], previous, rate, refresh,
            )

        page.run_thread(fetch)

    def correct_reading(row: dict[str, Any]) -> None:
        def fetch() -> None:
            client = ApiClient(state.base_url, state.token)
            try:
                detail = client.get_due(row["id"])
            except (ApiError, ApiUnreachable):
                return
            finally:
                client.close()
            reading = detail.get("reading")
            if not reading:
                return
            open_reading_dialog(
                page, state, "dues.reading.title_correct", agreement_id,
                row["bs_year"], row["bs_month"], reading["previous_reading"],
                reading["rate_per_unit"], refresh, reading_id=reading["id"],
            )

        page.run_thread(fetch)

    def render(agreement: dict[str, Any], ledger: dict[str, Any], today_year: int, today_month: int) -> None:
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
        ledger_summary = ft.Text(
            f"{label('ledger.current_rent', rent=ledger['current_rent'])} · "
            f"{label('ledger.credit', amount=ledger['opening_credit_remaining'])} · "
            f"{label('ledger.outstanding', amount=ledger['totals']['balance'])}",
            size=14,
        )
        ledger_buttons = ft.Row(
            [
                ft.Button(
                    content=label("dues.rent_change.title"),
                    on_click=lambda e: open_rent_change_dialog(
                        page, state, agreement_id, today_year, refresh, month=today_month
                    ),
                )
            ]
        )
        ledger_header = ft.Row(
            [
                ft.Text(label("dues.col.overdue"), width=100, weight=ft.FontWeight.W_600),
                ft.Text(label("dues.col.balance"), width=100, weight=ft.FontWeight.W_600),
                ft.Text(label("dues.col.status"), width=120, weight=ft.FontWeight.W_600),
            ]
        )
        ledger_item_controls: list[ft.Control] = []
        if not ledger["items"]:
            ledger_item_controls.append(ft.Text(label("ledger.empty")))
        for row in ledger["items"]:
            ledger_item_controls.append(
                ft.Row(
                    [
                        ft.Text(f"{row['month_label_en']} — {row['billed']}", width=220),
                        ft.Text(row["balance"], width=100),
                        ft.Text(label(f"dues.status.{row['status']}"), width=120),
                        ft.TextButton(
                            content=label("dues.enter_reading"),
                            visible=row["reading_pending"],
                            on_click=lambda e, r=row: enter_reading(r, agreement),
                        ),
                        ft.TextButton(
                            content=label("dues.correct_reading"),
                            visible=not row["reading_pending"] and row["meter_reading_id"] is not None,
                            on_click=lambda e, r=row: correct_reading(r),
                        ),
                    ]
                )
            )
        ledger_list = ft.ListView(
            controls=ledger_item_controls,
            spacing=8,
            height=360,
            build_controls_on_demand=True,
        )
        controls.append(
            card(
                ft.Column(
                    [
                        ft.Text(label("ledger.title"), size=18, weight=ft.FontWeight.BOLD),
                        ledger_summary,
                        ledger_buttons,
                        ledger_header,
                        ledger_list,
                    ],
                    spacing=8,
                )
            )
        )
        history: list[ft.Control] = [ft.Text(label("ledger.rent_changes"), size=18, weight=ft.FontWeight.BOLD)]
        if not agreement.get("rent_changes"):
            history.append(ft.Text(label("ledger.no_changes")))
        for change in agreement.get("rent_changes", []):
            history.append(
                ft.Text(
                    f"{change['month_label_en']} → {change['new_rent']} ({change.get('reason') or '-'})"
                )
            )
        controls.append(card(ft.Column(history, spacing=6)))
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
        end_field = loc_field(
            "agreements.terminate.end_date", width=260, value=date.today().isoformat()
        )
        reason_field = loc_field("agreements.terminate.reason", width=360)
        form_status = ft.Text("", color=ft.Colors.ERROR)
        button = loc_button("agreements.terminate.confirm")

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
                title=loc_text("agreements.terminate.title"),
                content=ft.Column([end_field, reason_field, form_status], tight=True, spacing=10),
                actions=[
                    loc_text_button("agreements.terminate.cancel", on_click=lambda e: page.pop_dialog()),
                    button,
                ],
            )
        )

    page.run_thread(load)
    return root
