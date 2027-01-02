"""Properties screen: list, add/edit/archive, include archived toggle."""

from typing import Any

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.forms import confirm_dialog, error_text
from src.components.localized import loc_button, loc_field, loc_text, loc_text_button
from src.components.widgets import card
from src.labels import label
from src.state import AppState


def build_properties_view(page: ft.Page, state: AppState, go) -> ft.Control:
    body = ft.Column([ft.Text(label("common.loading"))], spacing=12)
    include_archived = ft.Checkbox(label=label("properties.include_archived"), value=False)
    status = ft.Text("")
    header = ft.Row(
        [
            ft.Text(label("properties.col.name"), weight=ft.FontWeight.BOLD, expand=True),
            ft.Text(label("properties.col.address"), weight=ft.FontWeight.BOLD, width=220),
            ft.Text(label("properties.col.units"), weight=ft.FontWeight.BOLD, width=150),
            ft.Container(width=260),
        ]
    )
    list_column = ft.Column(spacing=8)
    root = ft.Column(
        [
            ft.Text(label("properties.heading"), size=24, weight=ft.FontWeight.BOLD),
            ft.Row(
                [
                    ft.Button(content=label("properties.add"), on_click=lambda e: open_form(None)),
                    include_archived,
                    status,
                ],
                spacing=12,
            ),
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
            data = client.list_properties(bool(include_archived.value))
        except ApiUnreachable:
            body.controls = [ft.Text(label("startup.unreachable"), color=ft.Colors.ERROR)]
            page.update()
            return
        except ApiError as exc:
            body.controls = [ft.Text(error_text(exc.code, exc.params), color=ft.Colors.ERROR)]
            page.update()
            return
        finally:
            client.close()
        list_column.controls.clear()
        items = data.get("items", [])
        if not items:
            list_column.controls.append(ft.Text(label("properties.empty")))
        for prop in items:
            archived = bool(prop.get("is_archived"))
            list_column.controls.append(
                card(
                    ft.Row(
                        [
                            ft.Text(
                                prop["name"] + (" (archived)" if archived else ""),
                                weight=ft.FontWeight.W_600,
                                expand=True,
                            ),
                            ft.Text(str(prop.get("address") or "-"), width=220),
                            ft.Text(
                                f"{prop.get('occupied_count', 0)}/{prop.get('unit_count', 0)}",
                                width=150,
                            ),
                            ft.Row(
                                [
                                    ft.TextButton(
                                        content=label("properties.open"),
                                        on_click=lambda e, p=prop: go("property_detail", property_id=p["id"]),
                                    ),
                                    ft.TextButton(
                                        content=label("properties.edit"),
                                        disabled=archived,
                                        on_click=lambda e, p=prop: open_form(p),
                                    ),
                                    ft.TextButton(
                                        content=label("properties.archive"),
                                        disabled=archived,
                                        on_click=lambda e, p=prop: ask_archive(p),
                                    ),
                                ],
                                spacing=0,
                            ),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    )
                )
            )
        body.controls = [header, list_column]
        page.update()

    def save(payload: dict[str, Any], prop_id: int | None, status_text: ft.Text, button: ft.Button, dialog: ft.AlertDialog) -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            if prop_id is None:
                client.create_property(payload)
            else:
                client.update_property(prop_id, payload)
        except ApiError as exc:
            status_text.value = error_text(exc.code, exc.params)
            button.disabled = False
            button.content = label("properties.save")
            page.update()
            return
        except ApiUnreachable:
            status_text.value = label("startup.unreachable")
            button.disabled = False
            button.content = label("properties.save")
            page.update()
            return
        finally:
            client.close()
        page.pop_dialog()
        load()

    def open_form(prop: dict[str, Any] | None) -> None:
        name = loc_field("properties.field.name", value=(prop or {}).get("name", ""), width=420)
        address = loc_field("properties.field.address", value=(prop or {}).get("address") or "", width=420)
        notes = loc_field("properties.field.notes", value=(prop or {}).get("notes") or "", width=420, multiline=True)
        form_status = ft.Text("", color=ft.Colors.ERROR)
        save_button = loc_button("properties.save")

        def on_save(e) -> None:
            clean_name = (name.value or "").strip()
            if not clean_name:
                name.error = "Enter a property name"
                form_status.value = ""
                page.update()
                return
            name.error = None
            payload = {
                "name": clean_name,
                "address": (address.value or "").strip() or None,
                "notes": (notes.value or "").strip() or None,
            }
            save_button.disabled = True
            form_status.value = ""
            page.update()
            page.run_thread(save, payload, (prop or {}).get("id"), form_status, save_button, dialog)

        save_button.on_click = on_save
        dialog = ft.AlertDialog(
            title=loc_text(render=lambda: label("properties.form.title_edit" if prop else "properties.form.title_add")),
            content=ft.Column([name, address, notes, form_status], tight=True, spacing=10),
            actions=[
                loc_text_button("properties.cancel", on_click=lambda e: page.pop_dialog()),
                save_button,
            ],
        )
        page.show_dialog(dialog)

    def do_archive(prop: dict[str, Any]) -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            client.archive_property(prop["id"])
        except ApiError as exc:
            set_status(error_text(exc.code, exc.params))
            return
        except ApiUnreachable:
            set_status(label("startup.unreachable"))
            return
        finally:
            client.close()
        set_status(label("properties.archived_ok"), ok=True)
        load()

    def ask_archive(prop: dict[str, Any]) -> None:
        page.show_dialog(
            confirm_dialog(
                page,
                "properties.archive.title",
                "properties.archive.body",
                "properties.archive_yes",
                "properties.cancel",
                lambda: page.run_thread(do_archive, prop),
            )
        )

    include_archived.on_change = lambda e: page.run_thread(load)
    page.run_thread(load)
    return root
