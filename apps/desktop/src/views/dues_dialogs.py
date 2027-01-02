"""Shared dialogs for readings, discounts and rent changes."""

from typing import Any, Callable

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.forms import money_text, parse_money
from src.components.localized import (
    loc_button,
    loc_dropdown,
    loc_field,
    loc_text,
    loc_text_button,
)
from src.labels import error_message, label
from src.state import AppState

MONTH_NAMES = (
    "Baishakh",
    "Jestha",
    "Ashadh",
    "Shrawan",
    "Bhadra",
    "Ashwin",
    "Kartik",
    "Mangsir",
    "Poush",
    "Magh",
    "Falgun",
    "Chaitra",
)


def month_options(year: int):
    return [
        ft.dropdown.Option(key=str(m), text=f"{MONTH_NAMES[m - 1]} {year}")
        for m in range(1, 13)
    ]


def year_options(start_year: int):
    return [
        ft.dropdown.Option(key=str(y), text=str(y))
        for y in range(start_year, start_year + 6)
    ]


def previous_reading(
    agreement: dict[str, Any],
    readings: list[dict[str, Any]],
    bs_year: int,
    bs_month: int,
) -> str:
    previous = agreement.get("electricity_start_reading") or "0"
    for reading in readings:
        if (reading["bs_year"], reading["bs_month"]) < (bs_year, bs_month):
            previous = reading["new_reading"]
    return previous


def _run_save(
    page: ft.Page,
    state: AppState,
    button: ft.Button,
    status: ft.Text,
    save_key: str,
    action: Callable[[ApiClient], None],
    on_done: Callable[[], None],
) -> None:
    client = ApiClient(state.base_url, state.token)
    try:
        action(client)
    except (ApiError, ApiUnreachable) as exc:
        status.value = (
            error_message(exc.code, exc.params)
            if isinstance(exc, ApiError)
            else label("startup.unreachable")
        )
        button.disabled = False
        button.content = label(save_key)
        page.update()
        return
    finally:
        client.close()
    page.pop_dialog()
    on_done()


def open_reading_dialog(
    page: ft.Page,
    state: AppState,
    title_key: str,
    agreement_id: int,
    year: int,
    month: int,
    previous: str,
    rate: str,
    on_done: Callable[[], None],
    reading_id: int | None = None,
) -> None:
    correcting = reading_id is not None
    month_dropdown = (
        None
        if correcting
        else loc_dropdown(
            "dues.reading.month", width=260, value=str(month), options=month_options(year)
        )
    )
    previous_field = loc_field("dues.reading.previous", value=str(previous), read_only=True, width=220)
    new_field = loc_field("dues.reading.new", width=220)
    status = ft.Text("", color=ft.Colors.ERROR)
    preview = ft.Text("")
    reason_field = loc_field("dues.reading.reason", width=320) if correcting else None
    warning = loc_text("dues.reading.warning", size=12) if correcting else None
    save_key = "dues.reading.save"
    button = loc_button(save_key)

    def update_preview(e=None) -> None:
        raw = (new_field.value or "").strip()
        value = parse_money(raw) if raw else None
        prev = parse_money(previous)
        rate_value = parse_money(rate)
        if value is not None and prev is not None and rate_value is not None:
            units = value - prev
            preview.value = f"{money_text(units)} × {money_text(rate_value)} = {money_text(units * rate_value)}"
        else:
            preview.value = ""
        page.update()

    def save(client: ApiClient) -> None:
        new_value = str(parse_money(new_field.value))
        reason = (reason_field.value or "").strip() if reason_field else ""
        if reading_id is not None:
            client.correct_reading(reading_id, {"new_reading": new_value, "reason": reason})
        else:
            client.create_reading(
                {
                    "agreement_id": agreement_id,
                    "bs_year": year,
                    "bs_month": int(month_dropdown.value),
                    "new_reading": new_value,
                }
            )

    def on_click(e) -> None:
        raw = (new_field.value or "").strip()
        new_value = parse_money(raw) if raw else None
        if new_value is None:
            status.value = label("start.number_error")
            page.update()
            return
        reason = (reason_field.value or "").strip() if reason_field else ""
        if correcting and not reason:
            status.value = label("dues.reading.reason")
            page.update()
            return
        button.disabled = True
        button.content = label("common.please_wait")
        page.update()
        page.run_thread(_run_save, page, state, button, status, save_key, save, on_done)

    new_field.on_change = update_preview
    button.on_click = on_click
    page.show_dialog(
        ft.AlertDialog(
            title=loc_text(title_key),
            content=ft.Column(
                [c for c in (month_dropdown, previous_field, new_field, preview, reason_field, warning, status) if c],
                tight=True,
                spacing=10,
            ),
            actions=[
                loc_text_button("properties.cancel", on_click=lambda e: page.pop_dialog()),
                button,
            ],
        )
    )


def open_discount_dialog(
    page: ft.Page,
    state: AppState,
    due: dict[str, Any],
    on_done: Callable[[], None],
) -> None:
    amount_field = loc_field("dues.discount.amount", width=220)
    reason_field = loc_field("dues.discount.reason", width=320)
    balance_text = loc_text(
        render=lambda: label("dues.discount.balance", balance=money_text(due.get("balance"))),
        color=ft.Colors.ON_SURFACE_VARIANT,
    )
    status = ft.Text("", color=ft.Colors.ERROR)
    save_key = "dues.discount.save"
    button = loc_button(save_key)

    def save(client: ApiClient) -> None:
        client.add_discount(
            due["id"],
            {"amount": str(parse_money(amount_field.value)), "reason": (reason_field.value or "").strip()},
        )

    def on_click(e) -> None:
        amount = parse_money(amount_field.value)
        reason = (reason_field.value or "").strip()
        if amount is None or amount <= 0:
            status.value = label("start.number_error")
            page.update()
            return
        if not reason:
            status.value = label("dues.discount.reason")
            page.update()
            return
        button.disabled = True
        button.content = label("common.please_wait")
        page.update()
        page.run_thread(_run_save, page, state, button, status, save_key, save, on_done)

    button.on_click = on_click
    page.show_dialog(
        ft.AlertDialog(
            title=loc_text("dues.discount.title"),
            content=ft.Column([amount_field, reason_field, balance_text, status], tight=True, spacing=10),
            actions=[
                loc_text_button("properties.cancel", on_click=lambda e: page.pop_dialog()),
                button,
            ],
        )
    )


def open_void_discount_dialog(
    page: ft.Page,
    state: AppState,
    discount: dict[str, Any],
    on_done: Callable[[], None],
) -> None:
    reason_field = loc_field("dues.discount.void_reason", width=320)
    summary_parts = [
        money_text(discount.get("amount")) if discount.get("amount") else "",
        str(discount.get("reason") or ""),
    ]
    summary_text = " — ".join(part for part in summary_parts if part)
    status = ft.Text("", color=ft.Colors.ERROR)
    save_key = "dues.discount.void_save"
    button = loc_button(save_key)

    def save(client: ApiClient) -> None:
        client.void_discount(discount["id"], {"reason": (reason_field.value or "").strip()})

    def on_click(e) -> None:
        reason = (reason_field.value or "").strip()
        if not reason:
            status.value = label("dues.discount.void_reason")
            page.update()
            return
        button.disabled = True
        button.content = label("common.please_wait")
        page.update()
        page.run_thread(_run_save, page, state, button, status, save_key, save, on_done)

    button.on_click = on_click
    page.show_dialog(
        ft.AlertDialog(
            title=loc_text("dues.discount.void_title"),
            content=ft.Column(
                [c for c in (
                    loc_text(render=lambda: " — ".join(part for part in (
                        money_text(discount.get("amount")) if discount.get("amount") else "",
                        str(discount.get("reason") or ""),
                    ) if part)) if summary_text else None,
                    reason_field,
                    status,
                ) if c],
                tight=True,
                spacing=10,
            ),
            actions=[
                loc_text_button("properties.cancel", on_click=lambda e: page.pop_dialog()),
                button,
            ],
        )
    )


def open_rent_change_dialog(
    page: ft.Page,
    state: AppState,
    agreement_id: int,
    year: int,
    on_done: Callable[[], None],
    month: int | None = None,
) -> None:
    year_dropdown = loc_dropdown(
        "dues.rent_change.year", width=150, value=str(year), options=year_options(year)
    )
    month_dropdown = loc_dropdown(
        "dues.rent_change.years",
        width=260,
        value=str(month) if month else None,
        options=month_options(year),
    )
    rent_field = loc_field("dues.rent_change.new_rent", width=220)
    reason_field = loc_field("dues.rent_change.reason", width=320)
    status = ft.Text("", color=ft.Colors.ERROR)
    save_key = "dues.rent_change.save"
    button = loc_button(save_key)

    def save(client: ApiClient) -> None:
        client.create_rent_change(
            agreement_id,
            {
                "effective_bs_year": int(year_dropdown.value),
                "effective_bs_month": int(month_dropdown.value),
                "new_rent": str(parse_money(rent_field.value)),
                "reason": (reason_field.value or "").strip() or None,
            },
        )

    def on_click(e) -> None:
        if not year_dropdown.value:
            status.value = label("dues.rent_change.year")
            page.update()
            return
        if not month_dropdown.value:
            status.value = label("dues.rent_change.years")
            page.update()
            return
        rent = parse_money(rent_field.value)
        if rent is None or rent <= 0:
            status.value = label("start.rent_error")
            page.update()
            return
        button.disabled = True
        button.content = label("common.please_wait")
        page.update()
        page.run_thread(_run_save, page, state, button, status, save_key, save, on_done)

    button.on_click = on_click
    page.show_dialog(
        ft.AlertDialog(
            title=loc_text("dues.rent_change.title"),
            content=ft.Column(
                [year_dropdown, month_dropdown, rent_field, reason_field, status], tight=True, spacing=10
            ),
            actions=[
                loc_text_button("properties.cancel", on_click=lambda e: page.pop_dialog()),
                button,
            ],
        )
    )
