"""Single source of "today" for services and tests."""

import os
from datetime import date

from rentcore.bs_calendar import nepal_today


def today_ad() -> date:
    fake = os.environ.get("RENTAPP_FAKE_TODAY")
    if fake:
        try:
            return date.fromisoformat(fake)
        except ValueError:
            pass
    return nepal_today()
