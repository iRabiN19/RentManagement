"""Legacy ledger review: fill verified values beside the raw transcription."""

from typing import Any

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.widgets import card
from src.labels import error_message, label
from src.state import AppState

FIELDS = (
    ("verified_date_bs", "date_raw", "legacy.field.date"),
    ("verified_rent", "rent_raw", "legacy.field.rent"),
    ("verified_unit_reading", "unit_reading_raw", "legacy.field.unit_reading"),
    ("verified_batti", "batti_raw", "legacy.field.batti"),
    ("verified_fohor", "fohor_raw", "legacy.field.fohor"),
)


def build_legacy_ledger_view(page: ft.Page, state: AppState) -> ft.Control:
    body = ft.Column([ft.Text(label("common.loading"))], spacing=12)
    summary = ft.Text("", weight=ft.FontWeight.BOLD)
    error_text = ft.Text("", color=ft.Colors.ERROR)
    status_filter = ft.Dropdown(
        label=label("legacy.status"),
        width=180,
        value="",
        options=[
            ft.dropdown.Option(key="", text=label("legacy.all")),
            ft.dropdown.Option(key="unconfirmed", text=label("legacy.unconfirmed")),
            ft.dropdown.Option(key="confirmed", text=label("legacy.confirmed")),
        ],
    )
    page_filter = ft.Dropdown(label=label("legacy.page"), width=160, value="")
    search_field = ft.TextField(label=label("legacy.search"), width=220)

    def load() -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            data = client.list_legacy_ledger(
                status_filter.value or None,
                int(page_filter.value) if page_filter.value else None,
                search_field.value or None,
            )
        except (ApiError, ApiUnreachable) as exc:
            error_text.value = (
                error_message(exc.code, exc.params)
                if isinstance(exc, ApiError)
                else label("startup.unreachable")
            )
            page.update()
            return
        finally:
            client.close()
        error_text.value = ""
        counts = data["summary"]
        summary.value = label(
            "legacy.summary",
            total=counts["total"],
            confirmed=counts["confirmed"],
            unconfirmed=counts["unconfirmed"],
        )
        if not page_filter.options:
            page_filter.options = [ft.dropdown.Option(key="", text=label("legacy.all_pages"))] + [
                ft.dropdown.Option(key=str(number), text=str(number)) for number in data["pages"]
            ]
        render(data["items"])

    def save_row(
        row_id: int,
        fields: dict[str, ft.TextField],
        status: ft.Text,
        button: ft.Button,
    ) -> None:
        payload = {key: (field.value or "").strip() or None for key, field in fields.items()}

        def do_save() -> None:
            client = ApiClient(state.base_url, state.token)
            try:
                client.update_legacy_ledger(row_id, payload)
            except (ApiError, ApiUnreachable) as exc:
                status.value = (
                    error_message(exc.code, exc.params)
                    if isinstance(exc, ApiError)
                    else label("startup.unreachable")
                )
                button.disabled = False
                button.content = label("legacy.save")
                page.update()
                return
            finally:
                client.close()
            load()

        button.disabled = True
        button.content = label("common.please_wait")
        status.value = ""
        page.update()
        page.run_thread(do_save)

    def render(items: list[dict[str, Any]]) -> None:
        if not items:
            body.controls = [ft.Text(label("legacy.empty"))]
            page.update()
            return
        controls: list[ft.Control] = []
        for row in items:
            badge = ft.Text(
                label("legacy.confirmed" if row["confirmed"] else "legacy.unconfirmed"),
                color=ft.Colors.PRIMARY if row["confirmed"] else ft.Colors.ERROR,
                weight=ft.FontWeight.W_600,
            )
            lines: list[ft.Control] = [
                ft.Row(
                    [
                        ft.Text(
                            label("legacy.row", page=row["source_page"], row=row["source_row"]),
                            weight=ft.FontWeight.BOLD,
                        ),
                        ft.Text(f"{label('legacy.tenant')}: {row['tenant_label_raw'] or '-'}"),
                        ft.Container(expand=True),
                        badge,
                    ]
                ),
                ft.Row(
                    [
                        ft.Text(label("legacy.raw"), width=220, weight=ft.FontWeight.W_600),
                        ft.Text(label("legacy.verified"), width=200, weight=ft.FontWeight.W_600),
                    ]
                ),
            ]
            fields: dict[str, ft.TextField] = {}
            for key, raw_key, label_key in FIELDS:
                field = ft.TextField(
                    label=label(label_key), value=row.get(key) or "", width=200, dense=True
                )
                fields[key] = field
                lines.append(
                    ft.Row(
                        [
                            ft.Text(
                                f"{label(label_key)}: {row.get(raw_key) or '-'}",
                                width=220,
                                selectable=True,
                            ),
                            field,
                        ]
                    )
                )
            notes = f"{label('legacy.field.notes')}: {row['notes'] or '-'}"
            if row.get("final_column_raw"):
                notes += f" · {label('legacy.field.final')}: {row['final_column_raw']}"
            lines.append(ft.Text(notes, selectable=True))
            if row.get("verified_by"):
                lines.append(ft.Text(f"{row['verified_by']} · {row.get('verified_at') or ''}", size=12))
            row_status = ft.Text("", color=ft.Colors.ERROR)
            save_button = ft.Button(content=label("legacy.save"))
            save_button.on_click = lambda e, rid=row["id"], f=fields, s=row_status, b=save_button: save_row(
                rid, f, s, b
            )
            lines.extend([row_status, ft.Row([save_button])])
            controls.append(card(ft.Column(lines, spacing=8)))
        body.controls = controls
        page.update()

    header = ft.Row(
        [
            status_filter,
            page_filter,
            search_field,
            ft.Button(content=label("legacy.apply"), on_click=lambda e: page.run_thread(load)),
        ],
        wrap=True,
    )
    root = ft.Column(
        [
            ft.Text(label("legacy.heading"), size=20, weight=ft.FontWeight.BOLD),
            summary,
            error_text,
            header,
            body,
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )
    page.run_thread(load)
    return root
