"""Tests for the backtest lake campaign's date-range scoping."""

from datetime import date

from scripts.backtests.run_backtest_lake_campaign import generate_dates


def test_default_range_unchanged():
    dates = generate_dates()
    assert len(dates) == 48
    assert dates[0] == "2024-01-01"
    assert dates[-1] == "2025-12-15"


def test_single_month_stays_within_that_month():
    # 2025-02-01 is a Saturday — day-1 must shift forward, not cross into January.
    dates = generate_dates(date(2025, 2, 1), date(2025, 2, 28), dates_per_month=3)
    assert all(d.startswith("2025-02") for d in dates)
    assert len(dates) == 3


def test_quarter_range_spans_three_months_two_per_month():
    dates = generate_dates(date(2025, 1, 1), date(2025, 3, 31), dates_per_month=2)
    assert len(dates) == 6
    months = {d[:7] for d in dates}
    assert months == {"2025-01", "2025-02", "2025-03"}


def test_dates_per_month_one_uses_first_of_month():
    dates = generate_dates(date(2025, 6, 1), date(2025, 6, 30), dates_per_month=1)
    assert len(dates) == 1
    assert dates[0].startswith("2025-06")


def test_no_weekend_dates():
    dates = generate_dates(date(2024, 1, 1), date(2025, 12, 31), dates_per_month=3)
    for d in dates:
        assert date.fromisoformat(d).weekday() < 5, f"{d} falls on a weekend"
