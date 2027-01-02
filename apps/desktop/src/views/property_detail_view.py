"""Property detail: info and units table with add/edit/archive and Start agreement."""

from typing import Any

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.forms import confirm_dialog, error_text
from src.components.localized import loc_button, loc_dropdown, loc_field, loc_text, loc_text_button
from src.components.widgets import card
from src.labels import label
from src.state import AppState

UNIT_TYPES = [("flat", "units.type.flat"), ("house", "units.type.house"), ("shop", "units.type.shop")]


def build_property_detail_view(page: ft.Page, state: AppState, go, property_id: int) -> ft.Control:
    body = ft.Column([ft.Text(label("common.loading"))], spacing=12)
    status = ft.Text("")
    root = ft.Column(
        [
            ft.Row(
                [
                    ft.TextButton(content=label("properties.back"), on_click=lambda e: go("properties")),
                    ft.Text(label("properties.detail.title"), size=22, weight=ft.FontWeight.BOLD),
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
            props = client.list_properties(include_archived=True)["items"]
            prop = next((p for p in props if p["id"] == property_id), None)
            if prop is None:
                raise ApiError(404, "PROPERTY_NOT_FOUND", {}, "")
            units = client.list_property_units(property_id, include_archived=True)["items"]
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
        render(prop, units)
        page.update()

    def render(prop: dict[str, Any], units: list[dict[str, Any]]) -> None:
        info = card(
            ft.Column(
                [
                    ft.Text(prop["name"], size=20, weight=ft.FontWeight.BOLD),
                    ft.Text(f"{label('properties.field.address')}: {prop.get('address') or '-'}"),
                    ft.Text(f"{label('properties.field.notes')}: {prop.get('notes') or '-'}"),
                ],
                spacing=6,
            )
        )
        rows: list[ft.Control] = [
            ft.Row(
                [
                    ft.Text(label("units.heading"), size=18, weight=ft.FontWeight.BOLD),
                    ft.Container(expand=True),
                    ft.Button(
                        content=label("units.add"),
                        disabled=bool(prop.get("is_archived")),
                        on_click=lambda e: open_unit_form(None),
                    ),
                ]
            )
        ]
        if not units:
            rows.append(ft.Text(label("units.empty")))
        for unit in units:
            occupied = unit["status"] == "occupied"
            status_text = (
                label("units.status.occupied", tenant=unit.get("tenant_name") or "?")
                if occupied
                else label("units.status.vacant")
            )
            actions = [
                ft.TextButton(
                    content=label("units.start_agreement"),
                    disabled=occupied or bool(unit.get("is_archived")),
                    on_click=lambda e, u=unit: go(
                        "start_agreement", unit_id=u["id"], tenant_id=None, back_property=property_id
                    ),
                ),
                ft.TextButton(
                    content=label("properties.edit"),
                    disabled=bool(unit.get("is_archived")),
                    on_click=lambda e, u=unit: open_unit_form(u),
                ),
                ft.TextButton(
                    content=label("properties.archive"),
                    disabled=bool(unit.get("is_archived")),
                    on_click=lambda e, u=unit: ask_archive_unit(u),
                ),
            ]
            rows.append(
                card(
                    ft.Row(
                        [
                            ft.Text(unit["label"], weight=ft.FontWeight.W_600, expand=True),
                            ft.Text(label(f"units.type.{unit['unit_type']}"), width=90),
                            ft.Text(str(unit.get("floor") or "-"), width=110),
                            ft.Text(status_text, width=240),
                            ft.Row(actions, spacing=0),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    )
                )
            )
        body.controls = [info] + rows

    def save_unit(payload: dict[str, Any], unit_id: int | None, form_status: ft.Text, button: ft.Button) -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            if unit_id is None:
                client.create_unit(property_id, payload)
            else:
                client.update_unit(unit_id, payload)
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

    def open_unit_form(unit: dict[str, Any] | None) -> None:
        label_field = loc_field("units.field.label", value=(unit or {}).get("label", ""), width=420)
        type_field = loc_dropdown(
            "units.field.type",
            width=420,
            value=(unit or {}).get("unit_type", "flat"),
            options=[ft.dropdown.Option(key=key, text=label(text_key)) for key, text_key in UNIT_TYPES],
        )
        floor_field = loc_field("units.field.floor", value=(unit or {}).get("floor") or "", width=420)
        notes_field = loc_field("units.field.notes", value=(unit or {}).get("notes") or "", width=420)
        form_status = ft.Text("", color=ft.Colors.ERROR)
        save_button = loc_button("properties.save")

        def on_save(e) -> None:
            clean = (label_field.value or "").strip()
            if not clean:
                label_field.error = "Enter a unit label"
                page.update()
                return
            label_field.error = None
            payload = {
                "label": clean,
                "unit_type": type_field.value or "flat",
                "floor": (floor_field.value or "").strip() or None,
                "notes": (notes_field.value or "").strip() or None,
            }
            save_button.disabled = True
            form_status.value = ""
            page.update()
            page.run_thread(save_unit, payload, (unit or {}).get("id"), form_status, save_button)

        save_button.on_click = on_save
        page.show_dialog(
            ft.AlertDialog(
                title=loc_text(render=lambda: label("units.form.title_edit" if unit else "units.form.title_add")),
                content=ft.Column([label_field, type_field, floor_field, notes_field, form_status], tight=True, spacing=10),
                actions=[
                    loc_text_button("properties.cancel", on_click=lambda e: page.pop_dialog()),
                    save_button,
                ],
            )
        )

    def do_archive_unit(unit: dict[str, Any]) -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            client.archive_unit(unit["id"])
        except ApiError as exc:
            set_status(error_text(exc.code, exc.params))
            return
        except ApiUnreachable:
            set_status(label("startup.unreachable"))
            return
        finally:
            client.close()
        set_status(label("units.archived_ok"), ok=True)
        load()

    def ask_archive_unit(unit: dict[str, Any]) -> None:
        page.show_dialog(
            confirm_dialog(
                page,
                "units.archive.title",
                "units.archive.body",
                "properties.archive_yes",
                "properties.cancel",
                lambda: page.run_thread(do_archive_unit, unit),
            )
        )

    page.run_thread(load)
    return root
