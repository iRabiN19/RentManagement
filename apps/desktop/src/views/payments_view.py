"""Payments page: history, record payment, void and receipt dialog."""

from decimal import Decimal
from typing import Any

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.forms import money_text, parse_money
from src.components.localized import loc_button, loc_checkbox, loc_dropdown, loc_field, loc_text, loc_text_button
from src.components.widgets import card
from src.labels import error_message, label
from src.services import receipts as receipt_service
from src.state import AppState


def _error_text(exc: ApiError | ApiUnreachable) -> str:
    return (
        error_message(exc.code, exc.params)
        if isinstance(exc, ApiError)
        else label("startup.unreachable")
    )


def _receipt_dialog(page: ft.Page, state: AppState, payment_id: int, refresh) -> None:
    client = ApiClient(state.base_url, state.token)
    try:
        payment = client.get_payment(payment_id)
    except (ApiError, ApiUnreachable) as exc:
        page.show_dialog(
            ft.AlertDialog(
                title=loc_text("payments.receipt"),
                content=loc_text(render=lambda: _error_text(exc)),
            )
        )
        return
    finally:
        client.close()

    bs = payment["payment_date_bs"]
    lines: list[ft.Control] = [
        loc_text(
            render=lambda: f"{label('payments.receipt')}: {payment['receipt_no']}",
            size=18,
            weight=ft.FontWeight.BOLD,
        ),
        loc_text(
            render=lambda: f"{label('payments.date')}: {payment['payment_date_ad']} "
            f"(BS {bs['year']}-{bs['month']}-{bs['day']})"
        ),
        loc_text(render=lambda: f"{label('payments.tenant')}: {payment['tenant_name'] or '-'}"),
        loc_text(
            render=lambda: f"{label('payments.unit')}: {payment['unit_label'] or '-'}"
            f" · {payment['property_name'] or '-'}"
        ),
    ]
    for allocation in payment["allocations"]:
        lines.append(
            loc_text(
                render=lambda a=allocation: f"{a['month_label_en']}: {a['amount']}",
                weight=ft.FontWeight.W_600,
            )
        )
    lines.extend(
        [
            loc_text(render=lambda: f"{label('payments.total')}: {payment['total_amount']}", weight=ft.FontWeight.BOLD),
            loc_text(render=lambda: f"{label('payments.method')}: {label('payments.cash')}"),
            loc_text(render=lambda: f"{label('payments.received_by')}: {payment['received_by_name'] or '-'}"),
        ]
    )
    if payment["note"]:
        lines.append(loc_text(render=lambda: f"{label('payments.note')}: {payment['note']}"))
    if payment["is_void"]:
        lines.append(
            loc_text(
                render=lambda: f"{label('payments.voided')}: {payment['void_reason'] or '-'}",
                color=ft.Colors.ERROR,
                weight=ft.FontWeight.BOLD,
            )
        )

    pdf_status = ft.Text("")
    lines.append(pdf_status)

    def save_pdf(e=None) -> None:
        pdf_status.value = ""
        page.update()

        def work() -> None:
            client = ApiClient(state.base_url, state.token)
            try:
                path = receipt_service.save_receipt_pdf(
                    client,
                    payment["id"],
                    payment["receipt_no"] or str(payment["id"]),
                    lang="ne",
                )
            except (ApiError, ApiUnreachable) as exc:
                pdf_status.value = _error_text(exc)
                page.update()
                return
            except OSError:
                pdf_status.value = label("payments.pdf.save_error")
                page.update()
                return
            finally:
                client.close()
            if receipt_service.open_file(path):
                pdf_status.value = label("payments.pdf.saved", path=str(path))
            else:
                pdf_status.value = label("payments.pdf.open_failed", path=str(path))
            page.update()

        page.run_thread(work)

    actions: list[ft.Control] = [
        loc_text_button("payments.pdf", on_click=save_pdf)
    ]
    if not payment["is_void"]:

        def after_void() -> None:
            page.pop_dialog()
            refresh()
            _receipt_dialog(page, state, payment_id, refresh)

        actions.append(
            loc_text_button(
                "payments.void",
                on_click=lambda e: open_void_payment_dialog(page, state, payment, after_void),
            )
        )
    actions.append(
        loc_text_button("payments.close", on_click=lambda e: page.pop_dialog())
    )
    page.show_dialog(
        ft.AlertDialog(
            title=loc_text(render=lambda: f"{label('payments.receipt')} {payment['receipt_no']}"),
            content=ft.Column(lines, tight=True, spacing=8),
            actions=actions,
        )
    )


def open_void_payment_dialog(
    page: ft.Page,
    state: AppState,
    payment: dict[str, Any],
    on_done,
) -> None:
    reason_field = loc_field("payments.void.reason", width=320)
    status = ft.Text("", color=ft.Colors.ERROR)
    button = loc_button("payments.void.save")

    def do_save() -> None:
        reason = (reason_field.value or "").strip()
        client = ApiClient(state.base_url, state.token)
        try:
            client.void_payment(payment["id"], {"reason": reason})
        except (ApiError, ApiUnreachable) as exc:
            status.value = _error_text(exc)
            button.disabled = False
            button.content = label("payments.void.save")
            page.update()
            return
        finally:
            client.close()
        page.pop_dialog()
        on_done()

    def on_click(e) -> None:
        if not (reason_field.value or "").strip():
            status.value = label("payments.void.reason")
            page.update()
            return
        button.disabled = True
        button.content = label("common.please_wait")
        page.update()
        page.run_thread(do_save)

    button.on_click = on_click
    page.show_dialog(
        ft.AlertDialog(
            title=loc_text("payments.void.title"),
            content=ft.Column([reason_field, status], tight=True, spacing=10),
            actions=[button],
        )
    )


def open_record_payment_dialog(page: ft.Page, state: AppState, refresh) -> None:
    client = ApiClient(state.base_url, state.token)
    try:
        dues = client.outstanding_dues()["items"]
        today_ad = client.get_today_calendar()["ad"]
    except (ApiError, ApiUnreachable) as exc:
        page.show_dialog(
            ft.AlertDialog(
                title=loc_text("payments.record.title"),
                content=loc_text(render=lambda: _error_text(exc)),
            )
        )
        return
    finally:
        client.close()

    groups: dict[int, list[dict[str, Any]]] = {}
    for due in dues:
        groups.setdefault(due["agreement_id"], []).append(due)
    options = []
    for agreement_id, group in groups.items():
        first = group[0]
        options.append(
            ft.dropdown.Option(
                key=str(agreement_id),
                text=f"{first['tenant_name'] or '-'} · {first['unit_label'] or '-'}",
            )
        )
    agreement_dropdown = loc_dropdown(
        "payments.agreement", width=320, options=options
    )
    if options:
        agreement_dropdown.value = options[0].key
    due_rows = ft.Column(spacing=8)
    fields: list[tuple[dict[str, Any], ft.Checkbox, ft.TextField]] = []

    def total_value() -> str:
        total = sum(
            (
                parse_money(field.value) or Decimal("0")
                for _, checkbox, field in fields
                if checkbox.value
            ),
            Decimal("0"),
        )
        return f"{label('payments.total')}: {money_text(total)}"

    total_text = loc_text(render=total_value, weight=ft.FontWeight.BOLD)
    date_field = loc_field("payments.payment_date", width=180, value=today_ad)
    note_field = loc_field("payments.note", width=320)
    status = ft.Text("", color=ft.Colors.ERROR)
    button = loc_button("payments.save")

    def recalc() -> None:
        total_text.value = total_value()
        page.update()

    def render_dues(e=None) -> None:
        fields.clear()
        due_rows.controls.clear()
        agreement_id = int(agreement_dropdown.value) if agreement_dropdown.value else None
        for due in dues:
            if due["agreement_id"] != agreement_id:
                continue
            checkbox = loc_checkbox(
                render=lambda d=due: f"{d['month_label_en']} · {label('payments.balance')}: {d['balance']}"
            )
            amount_field = loc_field(
                "payments.amount",
                value=due["balance"],
                width=140,
                disabled=True,
            )
            def toggle_due(e, c=checkbox, f=amount_field, d=due) -> None:
                f.disabled = not c.value
                if c.value:
                    f.value = d["balance"]
                recalc()

            checkbox.on_change = toggle_due
            amount_field.on_change = lambda e: recalc()
            fields.append((due, checkbox, amount_field))
            due_rows.controls.append(ft.Row([checkbox, amount_field], spacing=12))
        recalc()

    agreement_dropdown.on_change = render_dues
    if options:
        render_dues()

    def do_save(payload: dict[str, Any]) -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            created = client.create_payment(payload)
        except (ApiError, ApiUnreachable) as exc:
            status.value = _error_text(exc)
            button.disabled = False
            button.content = label("payments.save")
            page.update()
            return
        finally:
            client.close()
        page.pop_dialog()
        refresh()
        _receipt_dialog(page, state, created["id"], refresh)

    def on_click(e) -> None:
        if not agreement_dropdown.value:
            status.value = label("payments.select_due")
            page.update()
            return
        allocations = []
        for due, checkbox, amount_field in fields:
            if not checkbox.value:
                continue
            amount = parse_money(amount_field.value)
            if amount is None or amount <= 0:
                status.value = label("start.number_error")
                page.update()
                return
            allocations.append({"rent_due_id": due["id"], "amount": str(amount)})
        if not allocations:
            status.value = label("payments.select_due")
            page.update()
            return
        payload = {
            "agreement_id": int(agreement_dropdown.value),
            "payment_date_ad": (date_field.value or "").strip(),
            "allocations": allocations,
            "note": (note_field.value or "").strip() or None,
        }
        button.disabled = True
        button.content = label("common.please_wait")
        status.value = ""
        page.update()
        page.run_thread(do_save, payload)

    button.on_click = on_click
    page.show_dialog(
        ft.AlertDialog(
            title=loc_text("payments.record.title"),
            content=ft.Column(
                [agreement_dropdown, due_rows, total_text, date_field, note_field, status],
                tight=True,
                spacing=10,
                scroll=ft.ScrollMode.AUTO,
            ),
            actions=[button],
        )
    )


def build_payments_view(page: ft.Page, state: AppState) -> ft.Control:
    body = ft.Column([ft.Text(label("common.loading"))], spacing=12)
    status = ft.Text("", color=ft.Colors.ERROR)
    include_void = ft.Checkbox(label=label("payments.include_void"), value=True)
    search_field = ft.TextField(label=label("payments.search"), width=200)

    def load() -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            data = client.list_payments(include_void.value, search_field.value or "")
        except (ApiError, ApiUnreachable) as exc:
            status.value = _error_text(exc)
            page.update()
            return
        finally:
            client.close()
        status.value = ""
        render(data["items"])

    def refresh() -> None:
        page.run_thread(load)

    def render(items: list[dict[str, Any]]) -> None:
        controls: list[ft.Control] = []
        for payment in items:
            voided = payment["is_void"]
            row = ft.Row(
                [
                    ft.Text(payment["receipt_no"] or "-", width=110, weight=ft.FontWeight.W_600),
                    ft.Text(payment["payment_date_ad"], width=110),
                    ft.Text(payment["tenant_name"] or "-", width=150),
                    ft.Text(payment["unit_label"] or "-", width=80),
                    ft.Text(payment["total_amount"], width=90),
                    ft.Text(
                        label("payments.status.void" if voided else "payments.status.paid"),
                        width=70,
                        color=ft.Colors.ERROR if voided else ft.Colors.PRIMARY,
                        weight=ft.FontWeight.W_600,
                    ),
                    ft.TextButton(
                        content=label("payments.view_receipt"),
                        on_click=lambda e, pid=payment["id"]: _receipt_dialog(page, state, pid, refresh),
                    ),
                ]
            )
            controls.append(card(row))
        body.controls = controls or [ft.Text(label("payments.empty"))]
        page.update()

    header = ft.Row(
        [
            ft.Button(
                content=label("payments.record"),
                on_click=lambda e: open_record_payment_dialog(page, state, refresh),
            ),
            include_void,
            search_field,
            ft.Button(content=label("payments.apply"), on_click=lambda e: refresh()),
        ],
        wrap=True,
    )
    root = ft.Column(
        [
            ft.Text(label("payments.heading"), size=20, weight=ft.FontWeight.BOLD),
            header,
            status,
            body,
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )
    page.run_thread(load)
    return root
