"""Settings whitelist: defaults and validation for /api/v1/settings."""

from decimal import Decimal, InvalidOperation
from typing import Any

DEFAULTS: dict[str, Any] = {
    "default_due_day_bs": 5,
    "remind_days": 7,
    "electricity_rate_per_unit": "15",
    "landlord_name": "",
    "landlord_address": "",
    "landlord_phone": "",
    "backup_folder": "",
    "backup_hour": 2,
    "allow_lan": False,
}

INT_RANGES = {
    "default_due_day_bs": (1, 30),
    "remind_days": (0, 60),
    "backup_hour": (0, 23),
}

STR_LIMITS = {
    "landlord_name": 120,
    "landlord_address": 300,
    "landlord_phone": 30,
    "backup_folder": 300,
}


def validate_setting(key: str, value: Any) -> tuple[Any, str | None]:
    """Return (clean value, error reason). The reason is None when the value is valid."""
    if key in INT_RANGES:
        low, high = INT_RANGES[key]
        if isinstance(value, bool) or not isinstance(value, int):
            return None, f"must be a whole number between {low} and {high}"
        if not low <= value <= high:
            return None, f"must be between {low} and {high}"
        return value, None

    if key in STR_LIMITS:
        limit = STR_LIMITS[key]
        if not isinstance(value, str):
            return None, f"must be text up to {limit} characters"
        if len(value) > limit:
            return None, f"must be text up to {limit} characters"
        return value, None

    if key == "electricity_rate_per_unit":
        if not isinstance(value, str):
            return None, "must be a numeric string greater than 0 and at most 1000"
        try:
            amount = Decimal(value.strip())
        except InvalidOperation:
            return None, "must be a numeric string greater than 0 and at most 1000"
        if not amount.is_finite() or not (0 < amount <= 1000):
            return None, "must be a numeric string greater than 0 and at most 1000"
        return value.strip(), None

    if key == "allow_lan":
        if not isinstance(value, bool):
            return None, "must be true or false"
        return value, None

    raise KeyError(key)
