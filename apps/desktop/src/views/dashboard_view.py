"""Dashboard screen: totals, overdue dues and recent payments."""

from decimal import Decimal
from typing import Any

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.widgets import card
from src.labels import label
from src.state import AppState


def _safe_call(client: Any, method: str, *args, **kwargs) -> Any:
    if not hasattr(client, method):
        return None
    try:
        return getattr(client, method)(*args, **kwargs)
    except (ApiError, ApiUnreachable, AttributeError, KeyError, TypeError, ValueError):
        return None


def build_dashboard_view(page: ft.Page, state: AppState, go=None) -> ft.Control:
    body = ft.Column([ft.Text(label("common.loading"))], spacing=12)
    root = ft.Column(
        [
            ft.Text(label("dashboard.heading"), size=20, weight=ft.FontWeight.BOLD),
            body,
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    def load() -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            calendar = _safe_call(client, "get_today_calendar") or {}
            bs = calendar.get("bs", {}) if isinstance(calendar, dict) else {}
            year = bs.get("year")
            month = bs.get("month")
            if year is None or month is None:
                year = getattr(state, "dues_year", None)
                month = getattr(state, "dues_month", None)

            properties = _safe_call(client, "list_properties", include_archived=True)
            units = _safe_call(client, "list_units")
            tenants = _safe_call(client, "list_tenants", status="active")
            agreements = _safe_call(client, "list_agreements", status="active")

            property_count = len((properties or {}).get("items", [])) if isinstance(properties, dict) else 0
            unit_count = len((units or {}).get("items", [])) if isinstance(units, dict) else 0
            tenant_count = len((tenants or {}).get("items", [])) if isinstance(tenants, dict) else 0
            agreement_count = len((agreements or {}).get("items", [])) if isinstance(agreements, dict) else 0

            totals = None
            if year is not None and month is not None:
                dues_data = _safe_call(client, "list_dues", year, month)
                if isinstance(dues_data, dict):
                    totals = dues_data.get("totals")

            outstanding = _safe_call(client, "outstanding_dues")
            overdue_items = []
            if isinstance(outstanding, dict):
                for item in outstanding.get("items", []):
                    if int(item.get("overdue_days") or 0) > 0:
                        overdue_items.append(item)

            payments_data = _safe_call(client, "list_payments", include_void=False)
            recent_payments = []
            if isinstance(payments_data, dict):
                recent_payments = list(payments_data.get("items", []))[:5]
        except (ApiError, ApiUnreachable) as exc:
            body.controls = [ft.Text(str(exc))]
            page.update()
            return
        finally:
            client.close()

        controls: list[ft.Control] = []
        controls.append(
            ft.Row(
                [
                    card(ft.Text(f"{label('dashboard.properties')}: {property_count}")),
                    card(ft.Text(f"{label('dashboard.units')}: {unit_count}")),
                    card(ft.Text(f"{label('dashboard.tenants')}: {tenant_count}")),
                    card(ft.Text(f"{label('dashboard.agreements')}: {agreement_count}")),
                ],
                wrap=True,
                spacing=12,
            )
        )

        if totals:
            controls.append(
                ft.Row(
                    [
                        card(ft.Text(f"{label('dashboard.total.billed')}: {totals.get('billed', '0.00')}")),
                        card(ft.Text(f"{label('dashboard.total.paid')}: {totals.get('paid', '0.00')}")),
                        card(ft.Text(f"{label('dashboard.total.discounts')}: {totals.get('discounts', '0.00')}")),
                        card(ft.Text(f"{label('dashboard.total.balance')}: {totals.get('balance', '0.00')}")),
                    ],
                    wrap=True,
                    spacing=12,
                )
            )

        controls.append(ft.Text(label("dashboard.overdue_dues"), size=18, weight=ft.FontWeight.BOLD))
        if not overdue_items:
            controls.append(ft.Text(label("dashboard.no_overdue")))
        for item in overdue_items:
            controls.append(
                card(
                    ft.Text(
                        f"{item.get('tenant_name') or '-'} · {item.get('unit_label') or '-'} · "
                        f"{item.get('month_label_en') or '-'} · {item.get('balance', '0.00')} · "
                        f"{item.get('overdue_days', 0)} {label('dues.col.overdue').lower()}"
                    )
                )
            )

        controls.append(ft.Text(label("dashboard.recent_payments"), size=18, weight=ft.FontWeight.BOLD))
        if not recent_payments:
            controls.append(ft.Text(label("dashboard.no_payments")))
        for payment in recent_payments:
            controls.append(
                card(
                    ft.Text(
                        f"{payment.get('receipt_no') or '-'} · {payment.get('tenant_name') or '-'} · "
                        f"{payment.get('total_amount', '0.00')} · {payment.get('payment_date_ad', '-')}"
                    )
                )
            )

        body.controls = controls
        page.update()

    page.run_thread(load)
    return root