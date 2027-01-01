"""Start agreement form: tenant, vacant unit, AD start date, rent, due day, opening, charges."""

from decimal import Decimal
from typing import Any

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.forms import error_text, parse_date, parse_money
from src.components.widgets import card
from src.labels import label
from src.state import AppState


def build_start_agreement_view(
    page: ft.Page,
    state: AppState,
    go,
    unit_id: int | None = None,
    tenant_id: int | None = None,
    back_property: int | None = None,
) -> ft.Control:
    def go_back(e=None) -> None:
        if back_property is not None:
            go("property_detail", property_id=back_property)
        elif tenant_id is not None:
            go("tenant_detail", tenant_id=tenant_id)
        else:
            go("tenants")

    body = ft.Column([ft.Text(label("common.loading"))], spacing=12)
    root = ft.Column(
        [
            ft.Row(
                [
                    ft.TextButton(content=label("properties.back"), on_click=go_back),
                    ft.Text(label("start.heading"), size=22, weight=ft.FontWeight.BOLD),
                ]
            ),
            body,
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    def load() -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            settings = client.get_settings()
            tenants = client.list_tenants("active")["items"]
            units = client.list_units(status="vacant")["items"]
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
        state.settings = settings
        render(settings, tenants, units)
        page.update()

    def render(settings: dict[str, Any], tenants: list[dict[str, Any]], units: list[dict[str, Any]]) -> None:
        if tenant_id is not None:
            tenant_names = {t["id"]: t["full_name"] for t in tenants}
            # A tenant can be active and still not in the list if the list call failed; fetch safely.
            tenant_text = ft.Text(f"{label('start.tenant')}: {tenant_names.get(tenant_id, tenant_id)}")
            tenant_dropdown = None
        else:
            tenant_dropdown = ft.Dropdown(
                label=label("start.tenant"),
                width=460,
                value=None,
                options=[ft.dropdown.Option(key=str(t["id"]), text=t["full_name"]) for t in tenants],
            )
            tenant_text = None

        if unit_id is not None:
            chosen = next((u for u in units if u["id"] == unit_id), None)
            unit_desc = (
                f"{chosen['label']} — {chosen.get('property_name') or ''}"
                if chosen
                else f"#{unit_id}"
            )
            unit_text = ft.Text(f"{label('start.unit')}: {unit_desc}")
            unit_dropdown = None
        else:
            unit_dropdown = ft.Dropdown(
                label=label("start.unit"),
                width=460,
                value=None,
                options=[
                    ft.dropdown.Option(
                        key=str(u["id"]), text=f"{u['label']} — {u.get('property_name', '')}"
                    )
                    for u in units
                ],
            )
            unit_text = ft.Text(label("start.no_units"), color=ft.Colors.ERROR) if not units else None

        start = ft.TextField(label=label("start.start_date"), width=260, value="")
        rent = ft.TextField(label=label("start.rent"), width=260)
        due = ft.TextField(
            label=label("start.due_day"),
            width=200,
            value=str(settings.get("default_due_day_bs", 5)),
        )
        deposit = ft.TextField(label=label("start.deposit"), width=260, value="0")
        opening = ft.Dropdown(
            label=label("start.opening"),
            width=260,
            value="none",
            options=[
                ft.dropdown.Option(key="none", text=label("start.opening.none")),
                ft.dropdown.Option(key="owes", text=label("start.opening.owes")),
                ft.dropdown.Option(key="credit", text=label("start.opening.credit")),
            ],
        )
        opening_amount = ft.TextField(label=label("start.opening_amount"), width=260, value="0")
        opening_note = ft.TextField(label=label("start.opening_note"), width=460)
        electricity = ft.Checkbox(label=label("start.electricity"), value=False)
        reading = ft.TextField(label=label("start.electricity_reading"), width=260, visible=False)
        water = ft.Checkbox(label=label("start.water"), value=False)
        water_amount = ft.TextField(label=label("start.water_amount"), width=260, value="0", visible=False)
        waste = ft.Checkbox(label=label("start.waste"), value=False)
        waste_amount = ft.TextField(label=label("start.waste_amount"), width=260, value="0", visible=False)
        form_status = ft.Text("", color=ft.Colors.ERROR)
        save_button = ft.Button(content=label("start.save"))

        def toggle(e=None) -> None:
            reading.visible = bool(electricity.value)
            water_amount.visible = bool(water.value)
            waste_amount.visible = bool(waste.value)
            page.update()

        electricity.on_change = toggle
        water.on_change = toggle
        waste.on_change = toggle

        def do_save(payload: dict[str, Any]) -> None:
            client = ApiClient(state.base_url, state.token)
            try:
                created = client.create_agreement(payload)
            except ApiError as exc:
                if exc.code == "VALIDATION_ERROR" and exc.params.get("fields"):
                    names = ", ".join(str(f) for f in exc.params["fields"])
                    form_status.value = f"{error_text(exc.code, exc.params)} ({names})"
                else:
                    form_status.value = error_text(exc.code, exc.params)
                save_button.disabled = False
                save_button.content = label("start.save")
                page.update()
                return
            except ApiUnreachable:
                form_status.value = label("startup.unreachable")
                save_button.disabled = False
                save_button.content = label("start.save")
                page.update()
                return
            finally:
                client.close()
            if back_property is not None:
                go("agreement_detail", agreement_id=created["id"], back_property=back_property)
            elif tenant_id is not None:
                go("agreement_detail", agreement_id=created["id"], tenant_id=tenant_id)
            else:
                go("agreement_detail", agreement_id=created["id"])

        def on_save(e) -> None:
            tid = tenant_id if tenant_id is not None else (
                int(tenant_dropdown.value) if tenant_dropdown and tenant_dropdown.value else None
            )
            uid = unit_id if unit_id is not None else (
                int(unit_dropdown.value) if unit_dropdown and unit_dropdown.value else None
            )
            for field in (start, rent, due, deposit, opening_amount, reading, water_amount, waste_amount):
                field.error = None
            form_status.value = ""
            if tid is None:
                form_status.value = label("start.tenant_error")
                page.update()
                return
            if uid is None:
                form_status.value = label("start.unit_error")
                page.update()
                return
            start_value = parse_date(start.value)
            if start_value is None:
                start.error = label("start.date_error")
                page.update()
                return
            rent_value = parse_money(rent.value, allow_zero=False)
            if rent_value is None:
                rent.error = label("start.rent_error")
                page.update()
                return
            try:
                due_value = int((due.value or "").strip())
            except ValueError:
                due_value = 0
            if not 1 <= due_value <= 30:
                due.error = label("start.due_error")
                page.update()
                return
            deposit_value = parse_money(deposit.value)
            if deposit_value is None:
                deposit.error = label("start.number_error")
                page.update()
                return
            direction = opening.value if opening.value in ("owes", "credit") else None
            opening_value = parse_money(opening_amount.value)
            if opening_value is None:
                opening_amount.error = label("start.number_error")
                page.update()
                return
            if direction is None and opening_value != Decimal("0"):
                opening_amount.error = label("start.opening_error")
                page.update()
                return
            if direction is not None and opening_value <= 0:
                opening_amount.error = label("start.opening_error")
                page.update()
                return
            reading_value = None
            if electricity.value:
                reading_value = parse_money(reading.value)
                if reading_value is None:
                    reading.error = label("start.number_error")
                    page.update()
                    return
            water_value = parse_money(water_amount.value)
            waste_value = parse_money(waste_amount.value)
            if water_value is None:
                water_amount.error = label("start.number_error")
                page.update()
                return
            if waste_value is None:
                waste_amount.error = label("start.number_error")
                page.update()
                return
            payload: dict[str, Any] = {
                "tenant_id": tid,
                "unit_id": uid,
                "start_date_ad": start_value,
                "monthly_rent": str(rent_value),
                "due_day_bs": due_value,
                "deposit_amount": str(deposit_value),
                "opening_direction": direction,
                "opening_amount": str(opening_value),
                "opening_note": (opening_note.value or "").strip() or None,
                "electricity_enabled": bool(electricity.value),
                "electricity_start_reading": str(reading_value) if reading_value is not None else None,
                "water_enabled": bool(water.value),
                "water_amount": str(water_value),
                "waste_enabled": bool(waste.value),
                "waste_amount": str(waste_value),
            }
            save_button.disabled = True
            save_button.content = label("common.please_wait")
            page.update()
            page.run_thread(do_save, payload)

        save_button.on_click = on_save
        form = card(
            ft.Column(
                [
                    tenant_text if tenant_text is not None else tenant_dropdown,
                    unit_text if unit_text is not None else unit_dropdown,
                    start,
                    rent,
                    due,
                    deposit,
                    opening,
                    opening_amount,
                    opening_note,
                    electricity,
                    reading,
                    water,
                    water_amount,
                    waste,
                    waste_amount,
                    form_status,
                    ft.Row(
                        [
                            save_button,
                            ft.TextButton(content=label("start.cancel"), on_click=go_back),
                        ]
                    ),
                ],
                spacing=10,
            )
        )
        body.controls = [form]

    page.run_thread(load)
    return root
