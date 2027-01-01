"""Dues page: month view, filters, totals and row actions."""

from typing import Any

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.widgets import card
from src.labels import error_message, label
from src.state import AppState
from src.views.dues_dialogs import (
    MONTH_NAMES,
    open_discount_dialog,
    open_reading_dialog,
    open_void_discount_dialog,
    previous_reading,
)

STATUSES = ("paid", "paid_with_discount", "partly_paid", "overdue", "unpaid")


def _status_text(status: str) -> str:
    return label(f"dues.status.{status}")


def _due_detail_dialog(page: ft.Page, state: AppState, due_id: int, refresh) -> None:
    client = ApiClient(state.base_url, state.token)
    try:
        detail = client.get_due(due_id)
    except (ApiError, ApiUnreachable) as exc:
        page.show_dialog(
            ft.AlertDialog(
                title=ft.Text(label("dues.detail.title")),
                content=ft.Text(error_message(exc.code, exc.params) if isinstance(exc, ApiError) else label("startup.unreachable")),
            )
        )
        return
    finally:
        client.close()

    def after_void() -> None:
        page.pop_dialog()
        refresh()
        _due_detail_dialog(page, state, due_id, refresh)

    def void_discount(discount: dict[str, Any]) -> None:
        open_void_discount_dialog(page, state, discount, after_void)

    lines = [
        ft.Text(f"{label('dues.detail.month')}: {detail['month_label_en']}", weight=ft.FontWeight.BOLD),
        ft.Text(f"{label('dues.detail.due_date')}: {detail['due_date_ad']} (BS {detail['due_date_bs']['year']}-{detail['due_date_bs']['month']}-{detail['due_date_bs']['day']})"),
        ft.Text(f"{label('dues.detail.rent')}: {detail['rent_amount']}"),
        ft.Text(
            f"{label('dues.detail.electricity')}: "
            + (label("dues.reading_pending") if detail["reading_pending"] else detail["electricity_amount"])
        ),
        ft.Text(f"{label('dues.detail.water')}: {detail['water_amount']}"),
        ft.Text(f"{label('dues.detail.waste')}: {detail['waste_amount']}"),
        ft.Text(f"{label('dues.detail.opening')}: {detail['opening_applied']}"),
        ft.Text(f"{label('dues.detail.discounts')}: {detail['discounts_total']}"),
        ft.Text(f"{label('dues.detail.paid')}: {detail['paid_total']}"),
        ft.Text(f"{label('dues.detail.balance')}: {detail['balance']}", weight=ft.FontWeight.BOLD),
        ft.Text(f"{label('dues.col.status')}: {_status_text(detail['status'])}"),
        ft.Text(f"{label('dues.detail.overdue_days')}: {detail['overdue_days']}"),
        ft.Text(label("dues.detail.discount_history"), weight=ft.FontWeight.BOLD),
    ]
    for discount in detail.get("discounts", []):
        row = ft.Row(
            [
                ft.Text(
                    f"{discount['amount']} — {discount['reason']}"
                    + (" (voided: " + str(discount.get("void_reason") or "") + ")" if discount["is_void"] else "")
                ),
                ft.TextButton(
                    content=label("dues.detail.void"),
                    visible=not discount["is_void"],
                    on_click=lambda e, d=discount: void_discount(d),
                ),
            ]
        )
        lines.append(row)
    lines.append(ft.Text(label("dues.detail.allocations"), weight=ft.FontWeight.BOLD))
    allocations = detail.get("allocations", [])
    if not allocations:
        lines.append(ft.Text(label("dues.detail.no_payments")))
    for allocation in allocations:
        text = f"{allocation['receipt_no']} — {allocation['payment_date_ad']} — {allocation['amount']}"
        if allocation.get("is_void"):
            text += f" ({label('dues.detail.voided')})"
        lines.append(ft.Text(text))
    page.show_dialog(
        ft.AlertDialog(
            title=ft.Text(label("dues.detail.title")),
            content=ft.Column(lines, tight=True, spacing=8, scroll=ft.ScrollMode.AUTO),
            actions=[ft.TextButton(content=label("dues.detail.close"), on_click=lambda e: page.pop_dialog())],
        )
    )


def build_dues_view(page: ft.Page, state: AppState, go) -> ft.Control:
    body = ft.Column([ft.Text(label("common.loading"))], spacing=12)
    status_text = ft.Text("", color=ft.Colors.ERROR)
    totals_row = ft.Row(spacing=12)
    status_filter = ft.Dropdown(
        label=label("dues.status"),
        width=180,
        value="",
        options=[ft.dropdown.Option(key="", text=label("dues.all"))]
        + [ft.dropdown.Option(key=s, text=_status_text(s)) for s in STATUSES],
    )
    property_filter = ft.Dropdown(label=label("dues.property"), width=200, value="")
    search_field = ft.TextField(label=label("dues.search"), width=220)

    def refresh() -> None:
        page.run_thread(load)

    def load() -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            calendar = client.get_today_calendar()
            properties = client.list_properties(include_archived=True)["items"]
            today_year = calendar["bs"]["year"]
            today_month = calendar["bs"]["month"]
            list_year = getattr(state, "dues_year", None) or today_year
            list_month = getattr(state, "dues_month", None) or today_month
            year_text = (selected_year.value or "").strip()
            if year_text:
                try:
                    list_year = int(year_text)
                except ValueError:
                    status_text.value = label("dues.year_error")
                    page.update()
                    return
            if selected_month.value:
                list_month = int(selected_month.value)
            settings = client.get_settings()
            data = client.list_dues(
                list_year,
                list_month,
                status_filter.value or None,
                int(property_filter.value) if property_filter.value else None,
                search_field.value or None,
            )
        except (ApiError, ApiUnreachable) as exc:
            status_text.value = error_message(exc.code, exc.params) if isinstance(exc, ApiError) else label("startup.unreachable")
            page.update()
            return
        finally:
            client.close()
        state.dues_year = list_year
        state.dues_month = list_month
        selected_year.value = str(list_year)
        selected_month.value = str(list_month)
        if not property_filter.options:
            property_filter.options = [ft.dropdown.Option(key="", text=label("dues.all"))] + [
                ft.dropdown.Option(key=str(p["id"]), text=p["name"]) for p in properties
            ]
        rate = str(settings.get("electricity_rate_per_unit", "15"))
        render(data, rate)

    selected_year = ft.TextField(label=label("dues.year"), width=110)
    selected_month = ft.Dropdown(
        label=label("dues.month"),
        width=160,
        options=[ft.dropdown.Option(key=str(m), text=MONTH_NAMES[m - 1]) for m in range(1, 13)],
    )

    def enter_reading(row: dict[str, Any]) -> None:
        def fetch() -> None:
            client = ApiClient(state.base_url, state.token)
            try:
                agreement = client.get_agreement(row["agreement_id"])
                readings = client.list_readings(row["agreement_id"])["items"]
                settings = client.get_settings()
                previous = previous_reading(agreement, readings, row["bs_year"], row["bs_month"])
                rate = str(settings.get("electricity_rate_per_unit", "15"))
            except (ApiError, ApiUnreachable):
                return
            finally:
                client.close()
            open_reading_dialog(
                page,
                state,
                "dues.reading.title_enter",
                row["agreement_id"],
                row["bs_year"],
                row["bs_month"],
                previous,
                rate,
                refresh,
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
                page,
                state,
                "dues.reading.title_correct",
                row["agreement_id"],
                row["bs_year"],
                row["bs_month"],
                reading["previous_reading"],
                reading["rate_per_unit"],
                refresh,
                reading_id=reading["id"],
            )

        page.run_thread(fetch)

    def render(data: dict[str, Any], rate: str) -> None:
        totals = data["totals"]
        totals_row.controls = [
            card(ft.Text(f"{label('dues.total.billed')}: {totals['billed']}")),
            card(ft.Text(f"{label('dues.total.paid')}: {totals['paid']}")),
            card(ft.Text(f"{label('dues.total.discounts')}: {totals['discounts']}")),
            card(ft.Text(f"{label('dues.total.balance')}: {totals['balance']}")),
        ]
        rows: list[ft.Control] = [
            ft.Row(
                [
                    ft.Text(label("dues.col.tenant"), width=140, weight=ft.FontWeight.W_600),
                    ft.Text(label("dues.col.unit"), width=90, weight=ft.FontWeight.W_600),
                    ft.Text(label("dues.col.rent"), width=80, weight=ft.FontWeight.W_600),
                    ft.Text(label("dues.col.electricity"), width=140, weight=ft.FontWeight.W_600),
                    ft.Text(label("dues.col.water"), width=70, weight=ft.FontWeight.W_600),
                    ft.Text(label("dues.col.waste"), width=70, weight=ft.FontWeight.W_600),
                    ft.Text(label("dues.col.discounts"), width=80, weight=ft.FontWeight.W_600),
                    ft.Text(label("dues.col.paid"), width=80, weight=ft.FontWeight.W_600),
                    ft.Text(label("dues.col.balance"), width=90, weight=ft.FontWeight.W_600),
                    ft.Text(label("dues.col.status"), width=110, weight=ft.FontWeight.W_600),
                    ft.Text(label("dues.col.overdue"), width=60, weight=ft.FontWeight.W_600),
                ]
            )
        ]
        if not data["items"]:
            rows.append(ft.Text(label("dues.empty")))
        for item in data["items"]:
            electricity = (
                label("dues.reading_pending")
                if item["reading_pending"]
                else item["electricity_amount"]
            )
            rows.append(
                ft.Row(
                    [
                        ft.Text(item["tenant_name"] or "-", width=140),
                        ft.Text(item["unit_label"] or "-", width=90),
                        ft.Text(item["rent_amount"], width=80),
                        ft.Text(electricity, width=140),
                        ft.Text(item["water_amount"], width=70),
                        ft.Text(item["waste_amount"], width=70),
                        ft.Text(item["discounts_total"], width=80),
                        ft.Text(item["paid_total"], width=80),
                        ft.Text(item["balance"], width=90),
                        ft.Text(_status_text(item["status"]), width=110),
                        ft.Text(str(item["overdue_days"]), width=60),
                    ]
                )
            )
            actions = ft.Row(
                [
                    ft.TextButton(
                        content=label("dues.enter_reading"),
                        disabled=not item["reading_pending"],
                        on_click=lambda e, row=item: enter_reading(row),
                    ),
                    ft.TextButton(
                        content=label("dues.correct_reading"),
                        disabled=item["meter_reading_id"] is None,
                        on_click=lambda e, row=item: correct_reading(row),
                    ),
                    ft.TextButton(
                        content=label("dues.add_discount"),
                        on_click=lambda e, row=item: open_discount_dialog(page, state, row, refresh),
                    ),
                    ft.TextButton(
                        content=label("dues.detail.title"),
                        on_click=lambda e, row=item: _due_detail_dialog(page, state, row["id"], refresh),
                    ),
                    ft.TextButton(
                        content=label("dues.open_ledger"),
                        on_click=lambda e, row=item: go("agreement_detail", agreement_id=row["agreement_id"]),
                    ),
                ],
                spacing=0,
            )
            rows.append(card(actions))
        body.controls = rows
        page.update()

    header = ft.Row(
        [
            selected_year,
            selected_month,
            ft.Button(content=label("dues.apply"), on_click=lambda e: refresh()),
            status_filter,
            property_filter,
            search_field,
        ],
        wrap=True,
    )
    root = ft.Column(
        [
            ft.Text(label("dues.heading"), size=20, weight=ft.FontWeight.BOLD),
            header,
            status_text,
            totals_row,
            body,
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )
    page.run_thread(load)
    return root
