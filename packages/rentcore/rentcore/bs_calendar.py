"""Bikram Sambat calendar facade.

This is the only module that imports the third-party ``nepali-datetime`` library.
All other rentcore modules stay standard-library only.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import NamedTuple

import nepali_datetime as _nd

from rentcore.errors import RuleViolation

BS_START_YEAR = 2070
BS_END_YEAR = 2100

BS_MONTH_NAMES_EN = (
    "Baishakh",
    "Jestha",
    "Ashadh",
    "Shrawan",
    "Bhadra",
    "Ashwin",
    "Kartik",
    "Mangsir",
    "Poush",
    "Magh",
    "Falgun",
    "Chaitra",
)
BS_MONTH_NAMES_NE = (
    "बैशाख",
    "जेठ",
    "असार",
    "साउन",
    "भदौ",
    "असोज",
    "कार्तिक",
    "मंसिर",
    "पुस",
    "माघ",
    "फागुन",
    "चैत",
)

_NEPAL_TZ = timezone(timedelta(hours=5, minutes=45))


class BSDate(NamedTuple):
    year: int
    month: int
    day: int


def _check_year_month(year: int, month: int) -> None:
    if not isinstance(year, int) or not BS_START_YEAR <= year <= BS_END_YEAR:
        raise RuleViolation("bs_date_out_of_range", value=year)
    if not isinstance(month, int) or not 1 <= month <= 12:
        raise RuleViolation("bs_date_out_of_range", value=month)


def bs_month_in_range(year: int, month: int) -> bool:
    return (
        isinstance(year, int)
        and isinstance(month, int)
        and BS_START_YEAR <= year <= BS_END_YEAR
        and 1 <= month <= 12
    )


def bs_month_lengths(year: int) -> tuple[int, ...]:
    if not isinstance(year, int) or not BS_START_YEAR <= year <= BS_END_YEAR:
        raise RuleViolation("bs_date_out_of_range", value=year)
    return tuple(_nd._days_in_month(year, month) for month in range(1, 13))


def ad_to_bs(day: date) -> BSDate:
    if not isinstance(day, date):
        raise RuleViolation("bs_date_out_of_range", value=day)
    not_bs = _nd.datetime.from_datetime_date(day)
    result = BSDate(not_bs.year, not_bs.month, not_bs.day)
    _check_year_month(result.year, result.month)
    if not 1 <= result.day <= bs_month_lengths(result.year)[result.month - 1]:
        raise RuleViolation("bs_date_out_of_range", value=result.day)
    return result


def bs_to_ad(year: int, month: int, day: int) -> date:
    _check_year_month(year, month)
    if not isinstance(day, int) or not 1 <= day <= bs_month_lengths(year)[month - 1]:
        raise RuleViolation("bs_date_out_of_range", value=day)
    return _nd.datetime(year, month, day).to_datetime_date()


def bs_month_start(year: int, month: int) -> date:
    return bs_to_ad(year, month, 1)


def bs_month_end(year: int, month: int) -> date:
    _check_year_month(year, month)
    return bs_to_ad(year, month, bs_month_lengths(year)[month - 1])


def bs_add_months(year: int, month: int, delta: int) -> tuple[int, int]:
    _check_year_month(year, month)
    ordinal = year * 12 + (month - 1) + delta
    new_year, new_month_index = divmod(ordinal, 12)
    new_month = new_month_index + 1
    _check_year_month(new_year, new_month)
    return new_year, new_month


def bs_month_ordinal(year: int, month: int) -> int:
    _check_year_month(year, month)
    return year * 12 + (month - 1)


def bs_compare(a: tuple[int, int] | BSDate, b: tuple[int, int] | BSDate) -> int:
    left = bs_month_ordinal(a[0], a[1])
    right = bs_month_ordinal(b[0], b[1])
    return (left > right) - (left < right)


def nepal_today() -> date:
    return datetime.now(_NEPAL_TZ).date()


def bs_today(today: date | None = None) -> BSDate:
    return ad_to_bs(today if today is not None else nepal_today())


def month_label(year: int, month: int, lang: str = "en") -> str:
    _check_year_month(year, month)
    names = BS_MONTH_NAMES_NE if lang == "ne" else BS_MONTH_NAMES_EN
    return f"{names[month - 1]} {year}"


__all__ = [
    "BSDate",
    "BS_END_YEAR",
    "BS_MONTH_NAMES_EN",
    "BS_MONTH_NAMES_NE",
    "BS_START_YEAR",
    "ad_to_bs",
    "bs_add_months",
    "bs_compare",
    "bs_month_end",
    "bs_month_in_range",
    "bs_month_lengths",
    "bs_month_ordinal",
    "bs_month_start",
    "bs_to_ad",
    "bs_today",
    "month_label",
    "nepal_today",
]
