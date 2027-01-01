"""Reports screen: monthly income from payments."""

from decimal import Decimal
from typing import Any

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.forms import money_text
from src.components.widgets import card
from src.labels import label
from src.state import AppState
from src.views.dues_dialogs import MONTH_NAMES


def _safe_call(client: Any, method: str, *args, **kwargs) -> Any:
    if not hasattr(client, method):
        return None
    try:
        return getattr(client, method)(*args, **kwargs)
    except (ApiError, ApiUnreachable, AttributeError, KeyError, TypeError, ValueError):
        return None


def build_reports_view(page: ft.Page, state: AppState, go=None) -> ft.Control:
    body = ft.Column([ft.Text(label("common.loading"))], spacing=12)
    root = ft.Column(
        [
            ft.Text(label("reports.heading"), size=20, weight=ft.FontWeight.BOLD),
            body,
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    def load() -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            payments_data = _safe_call(client, "list_payments", include_void=False)
        except (ApiError, ApiUnreachable) as exc:
            body.controls = [ft.Text(str(exc))]
            page.update()
            return
        finally:
            client.close()

        items = []
        if isinstance(payments_data, dict):
            items = payments_data.get("items", [])

        grouped: dict[tuple[int, int], Decimal] = {}
        for payment in items:
            if payment.get("is_void"):
                continue
            bs = payment.get("payment_date_bs") or {}
            try:
                year = int(bs.get("year"))
                month = int(bs.get("month"))
            except (TypeError, ValueError):
                continue
            try:
                amount = Decimal(str(payment.get("total_amount", "0")))
            except Exception:
                amount = Decimal("0")
            grouped[(year, month)] = grouped.get((year, month), Decimal("0")) + amount

        total_income = sum(grouped.values(), Decimal("0"))
        controls: list[ft.Control] = [
            ft.Text(label("reports.monthly_income"), size=18, weight=ft.FontWeight.BOLD)
        ]
        if not grouped:
            controls.append(ft.Text(label("reports.empty")))
        else:
            for (year, month), amount in sorted(grouped.items(), reverse=True):
                month_name = MONTH_NAMES[month - 1] if 1 <= month <= 12 else str(month)
                controls.append(card(ft.Text(f"{month_name} {year}: {money_text(amount)}")))
            controls.append(
                ft.Text(f"{label('reports.total_income')}: {money_text(total_income)}", weight=ft.FontWeight.BOLD)
            )

        body.controls = controls
        page.update()

    page.run_thread(load)
    return root