"""Shared desktop form helpers: field builders, validation and error text."""

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

import flet as ft

from rentcore.money import format_money

from src.components.localized import loc_text, loc_text_button
from src.labels import error_message, get_language, label


def text_field(key: str, value: str | None = "", width: int = 420, **kwargs) -> ft.TextField:
    return ft.TextField(label=label(key), value=value or "", width=width, **kwargs)


def money_text(value: Any) -> str:
    if value is None or value == "":
        return label("common.value_unknown")
    try:
        return format_money(Decimal(str(value)), get_language())
    except (InvalidOperation, ValueError):
        return str(value)


def parse_money(raw: str | None, *, allow_zero: bool = True) -> Decimal | None:
    text = (raw or "").strip()
    if not text:
        return Decimal("0") if allow_zero else None
    try:
        value = Decimal(text)
    except InvalidOperation:
        return None
    if not value.is_finite():
        return None
    if value < 0 or (value == 0 and not allow_zero):
        return None
    return value


def parse_date(raw: str | None) -> str | None:
    text = (raw or "").strip()
    if not text:
        return None
    try:
        date.fromisoformat(text)
    except ValueError:
        return None
    return text


def error_text(exc_code: str, params: dict | None = None) -> str:
    return error_message(exc_code, params)


def confirm_dialog(
    page: ft.Page,
    title_key: str,
    body_key: str,
    yes_key: str,
    no_key: str,
    on_yes,
) -> ft.AlertDialog:
    def yes(e) -> None:
        page.pop_dialog()
        on_yes()

    return ft.AlertDialog(
        title=loc_text(title_key),
        content=loc_text(body_key),
        actions=[
            loc_text_button(no_key, on_click=lambda e: page.pop_dialog()),
            loc_text_button(yes_key, on_click=yes),
        ],
    )
