from datetime import date, datetime, timedelta, timezone

import pytest

from rentcore.bs_calendar import (
    BSDate,
    ad_to_bs,
    bs_add_months,
    bs_month_end,
    bs_month_lengths,
    bs_month_start,
    bs_to_ad,
    bs_today,
    nepal_today,
)
from rentcore.errors import RuleViolation

# Official pairs checked against the Nepali calendar.
KNOWN_PAIRS = [
    (2082, 1, 1, date(2025, 4, 14)),
    (2082, 8, 25, date(2025, 12, 11)),
    (2082, 9, 1, date(2025, 12, 16)),
    (2082, 12, 30, date(2026, 4, 13)),
    (2075, 1, 1, date(2018, 4, 14)),
    (2080, 1, 1, date(2023, 4, 14)),
    (2081, 1, 1, date(2024, 4, 13)),
    (2082, 4, 1, date(2025, 7, 17)),
    (2082, 5, 1, date(2025, 8, 17)),
    (2082, 6, 1, date(2025, 9, 17)),
]


@pytest.mark.parametrize("year,month,day,ad", KNOWN_PAIRS)
def test_known_pairs_both_ways(year, month, day, ad):
    assert bs_to_ad(year, month, day) == ad
    assert ad_to_bs(ad) == BSDate(year, month, day)


def test_round_trip_dates():
    start = date(2020, 1, 1)
    for offset in range(0, 3000, 17):
        ad = start + timedelta(days=offset)
        bs = ad_to_bs(ad)
        assert bs_to_ad(bs.year, bs.month, bs.day) == ad


def test_month_lengths_and_boundaries():
    for year in range(2075, 2091):
        lengths = bs_month_lengths(year)
        assert len(lengths) == 12
        assert all(29 <= days <= 32 for days in lengths)
        assert sum(lengths) in (365, 366)
        for month in range(1, 13):
            start = bs_month_start(year, month)
            end = bs_month_end(year, month)
            assert start == bs_to_ad(year, month, 1)
            assert end == bs_to_ad(year, month, lengths[month - 1])
            assert (end - start).days == lengths[month - 1] - 1


def test_add_months_crosses_years():
    assert bs_add_months(2082, 12, 1) == (2083, 1)
    assert bs_add_months(2082, 1, -1) == (2081, 12)


@pytest.mark.parametrize("year,month,day", [(2069, 1, 1), (2101, 1, 1), (2082, 0, 1), (2082, 13, 1), (2082, 8, 33)])
def test_out_of_range_raises(year, month, day):
    with pytest.raises(RuleViolation) as exc:
        bs_to_ad(year, month, day)
    assert exc.value.code == "bs_date_out_of_range"


def test_ad_to_bs_rejects_non_date():
    with pytest.raises(RuleViolation) as exc:
        ad_to_bs("2025-04-14")
    assert exc.value.code == "bs_date_out_of_range"


def test_today_helpers_use_nepal_time():
    fixed = datetime(2025, 12, 14, 20, 0, tzinfo=timezone.utc)
    expected = fixed.astimezone(timezone(timedelta(hours=5, minutes=45))).date()
    assert expected == date(2025, 12, 15)
    assert bs_today(expected) == ad_to_bs(expected)
    assert nepal_today() == datetime.now(timezone(timedelta(hours=5, minutes=45))).date()
