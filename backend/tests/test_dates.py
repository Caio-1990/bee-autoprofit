"""Datas de competência (parcelas mensais)."""

from datetime import date

from bee_autoprofit.domain.dates import add_calendar_months


def test_add_calendar_months_basic() -> None:
    assert add_calendar_months(date(2026, 1, 15), 1) == date(2026, 2, 15)
    assert add_calendar_months(date(2026, 1, 15), 12) == date(2027, 1, 15)


def test_add_calendar_months_end_of_month() -> None:
    assert add_calendar_months(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert add_calendar_months(date(2024, 1, 31), 1) == date(2024, 2, 29)
