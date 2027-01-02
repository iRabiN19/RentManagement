"""Settings screen: general form, change password and About."""

from decimal import Decimal, InvalidOperation

import flet as ft

from src.api_client import ApiClient, ApiError, ApiUnreachable
from src.components.widgets import card
from src.config import APP_VERSION
from src.labels import error_message, label, set_language
from src.state import AppState

INT_RULES = {
    "default_due_day_bs": (1, 30),
    "remind_days": (0, 60),
    "backup_hour": (0, 23),
}
TEXT_RULES = {
    "landlord_name": 120,
    "landlord_address": 300,
    "landlord_phone": 30,
    "backup_folder": 300,
}
FIELD_LABELS = {
    "default_due_day_bs": "settings.due_day",
    "remind_days": "settings.remind_days",
    "backup_hour": "settings.backup_hour",
    "electricity_rate_per_unit": "settings.rate",
    "landlord_name": "settings.landlord_name",
    "landlord_address": "settings.landlord_address",
    "landlord_phone": "settings.landlord_phone",
    "backup_folder": "settings.backup_folder",
}


def build_settings_view(page: ft.Page, state: AppState, on_language_change=None) -> ft.Control:
    body = ft.Column([ft.Text(label("common.loading"))], spacing=20)
    root = ft.Column(
        [
            ft.Text(label("settings.heading"), size=24, weight=ft.FontWeight.BOLD),
            body,
        ],
        spacing=16,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    def load() -> None:
        client = ApiClient(state.base_url, state.token)
        try:
            settings = client.get_settings()
            health = client.health()
        except ApiUnreachable:
            body.controls = [ft.Text(label("startup.unreachable"), color=ft.Colors.ERROR)]
            page.update()
            return
        except ApiError as exc:
            body.controls = [
                ft.Text(error_message(exc.code, exc.params), color=ft.Colors.ERROR)
            ]
            page.update()
            return
        finally:
            client.close()
        state.settings = settings
        state.health = health
        build_form(settings, health)
        page.update()

    def build_form(settings: dict, health: dict) -> None:
        fields: dict[str, ft.TextField] = {}
        for key, (low, high) in INT_RULES.items():
            fields[key] = ft.TextField(
                label=label(FIELD_LABELS[key]),
                value=str(settings[key]),
                width=520,
                keyboard_type=ft.KeyboardType.NUMBER,
            )
        for key, limit in TEXT_RULES.items():
            fields[key] = ft.TextField(
                label=label(FIELD_LABELS[key]),
                value=settings[key],
                width=520,
                multiline=key == "landlord_address",
                helper=label("settings.backup_folder_help") if key == "backup_folder" else None,
            )
        fields["electricity_rate_per_unit"] = ft.TextField(
            label=label("settings.rate"),
            value=str(settings["electricity_rate_per_unit"]),
            width=520,
        )
        allow_lan = ft.Switch(label=label("settings.allow_lan"), value=bool(settings["allow_lan"]))
        language = ft.Dropdown(
            label=label("settings.language"),
            options=[
                ft.dropdown.Option("ne", "नेपाली"),
                ft.dropdown.Option("en", "English"),
            ],
            value=str(settings.get("language", "ne")),
            width=520,
        )
        form_status = ft.Text("")
        save_button = ft.Button(content=label("settings.save"))

        def apply_values(values: dict) -> None:
            for key in INT_RULES:
                fields[key].value = str(values[key])
            for key in TEXT_RULES:
                fields[key].value = str(values[key])
            fields["electricity_rate_per_unit"].value = str(values["electricity_rate_per_unit"])
            allow_lan.value = bool(values["allow_lan"])
            if "language" in values:
                language.value = str(values["language"])
            for field in fields.values():
                field.error = None

        def collect_changes() -> tuple[dict, bool]:
            has_errors = False
            values: dict = {}
            for key, (low, high) in INT_RULES.items():
                raw = (fields[key].value or "").strip()
                try:
                    number = int(raw)
                except ValueError:
                    number = None
                if number is None or not low <= number <= high:
                    fields[key].error = label("settings.error.int", low=low, high=high)
                    has_errors = True
                else:
                    fields[key].error = None
                    values[key] = number
            for key, limit in TEXT_RULES.items():
                value = fields[key].value or ""
                if len(value) > limit:
                    fields[key].error = label("settings.error.text", limit=limit)
                    has_errors = True
                else:
                    fields[key].error = None
                    values[key] = value
            rate_raw = (fields["electricity_rate_per_unit"].value or "").strip()
            try:
                rate = Decimal(rate_raw)
                rate_ok = rate.is_finite() and 0 < rate <= 1000
            except InvalidOperation:
                rate_ok = False
            if rate_ok:
                fields["electricity_rate_per_unit"].error = None
                values["electricity_rate_per_unit"] = rate_raw
            else:
                fields["electricity_rate_per_unit"].error = label("settings.error.rate")
                has_errors = True
            values["allow_lan"] = bool(allow_lan.value)
            values["language"] = str(language.value or "ne")
            current = state.settings or {}
            changes = {key: value for key, value in values.items() if current.get(key) != value}
            return changes, has_errors

        def do_save(changes: dict) -> None:
            client = ApiClient(state.base_url, state.token)
            try:
                updated = client.update_settings(changes)
            except ApiError as exc:
                form_status.value = error_message(exc.code, exc.params)
                form_status.color = ft.Colors.ERROR
            except ApiUnreachable:
                form_status.value = label("startup.unreachable")
                form_status.color = ft.Colors.ERROR
            else:
                state.settings = updated
                apply_values(updated)
                if "language" in changes:
                    set_language(str(updated.get("language", "ne")))
                    if on_language_change is not None:
                        on_language_change()
                form_status.value = label("common.saved")
                form_status.color = ft.Colors.PRIMARY
            finally:
                client.close()
                save_button.disabled = False
                save_button.content = label("settings.save")
                page.update()

        def on_save(e) -> None:
            changes, has_errors = collect_changes()
            form_status.value = ""
            if has_errors:
                page.update()
                return
            if not changes:
                form_status.value = label("common.no_changes")
                form_status.color = None
                page.update()
                return
            save_button.disabled = True
            save_button.content = label("common.please_wait")
            page.update()
            page.run_thread(do_save, changes)

        save_button.on_click = on_save

        general = card(
            ft.Column(
                [
                    ft.Text(label("settings.general"), size=18, weight=ft.FontWeight.BOLD),
                    fields["default_due_day_bs"],
                    fields["remind_days"],
                    fields["electricity_rate_per_unit"],
                    fields["landlord_name"],
                    fields["landlord_address"],
                    fields["landlord_phone"],
                    fields["backup_folder"],
                    fields["backup_hour"],
                    allow_lan,
                    language,
                    form_status,
                    save_button,
                ],
                spacing=12,
            )
        )

        old_pw = ft.TextField(label=label("settings.old_password"), password=True, width=360)
        new_pw = ft.TextField(label=label("settings.new_password"), password=True, width=360)
        confirm_pw = ft.TextField(
            label=label("settings.confirm_password"), password=True, width=360
        )
        account_status = ft.Text("")
        change_button = ft.Button(content=label("settings.change_submit"))

        def do_change(old: str, new: str) -> None:
            client = ApiClient(state.base_url, state.token)
            try:
                client.change_password(old, new)
            except ApiError as exc:
                account_status.value = error_message(exc.code, exc.params)
                account_status.color = ft.Colors.ERROR
            except ApiUnreachable:
                account_status.value = label("startup.unreachable")
                account_status.color = ft.Colors.ERROR
            else:
                old_pw.value = ""
                new_pw.value = ""
                confirm_pw.value = ""
                account_status.value = label("settings.password.changed")
                account_status.color = ft.Colors.PRIMARY
            finally:
                client.close()
                change_button.disabled = False
                change_button.content = label("settings.change_submit")
                page.update()

        def on_change_password(e) -> None:
            old = old_pw.value or ""
            new = new_pw.value or ""
            if not old:
                account_status.value = label("settings.password.error.old")
            elif len(new) < 8:
                account_status.value = label("settings.password.error.new")
            elif new != (confirm_pw.value or ""):
                account_status.value = label("settings.password.error.confirm")
            else:
                account_status.value = ""
                change_button.disabled = True
                change_button.content = label("common.please_wait")
                page.update()
                page.run_thread(do_change, old, new)
                return
            account_status.color = ft.Colors.ERROR
            page.update()

        change_button.on_click = on_change_password
        account = card(
            ft.Column(
                [
                    ft.Text(label("settings.account"), size=18, weight=ft.FontWeight.BOLD),
                    ft.Text(label("settings.change_password"), size=16),
                    old_pw,
                    new_pw,
                    confirm_pw,
                    account_status,
                    change_button,
                ],
                spacing=12,
            )
        )

        unknown = label("common.value_unknown")
        user = state.user or {}
        about_rows = [
            (label("settings.about.version"), APP_VERSION),
            (label("settings.about.api_url"), state.base_url),
            (label("settings.about.api_version"), str(health.get("api_version") or unknown)),
            (label("settings.about.schema_version"), str(health.get("schema_version") or unknown)),
            (label("settings.about.api_status"), str(health.get("status") or unknown)),
            (label("settings.about.username"), str(user.get("username") or unknown)),
            (label("settings.about.display_name"), str(user.get("display_name") or unknown)),
        ]
        about = card(
            ft.Column(
                [ft.Text(label("settings.about"), size=18, weight=ft.FontWeight.BOLD)]
                + [
                    ft.Row(
                        [
                            ft.Text(name, width=200, weight=ft.FontWeight.W_600),
                            ft.Text(value),
                        ]
                    )
                    for name, value in about_rows
                ],
                spacing=8,
            )
        )

        body.controls = [general, account, about]

    page.run_thread(load)
    return root
