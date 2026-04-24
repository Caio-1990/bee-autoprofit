"""Domínio de rateio mensal (Épico G, sem BD)."""

from datetime import date, datetime, timezone
from types import SimpleNamespace
import pytest

from bee_autoprofit.domain.allocation import (
    eligible_days_in_month,
    end_of_day_utc,
    month_bounds,
    state_at_end_of_day,
    stock_start_calendar_date,
)
from bee_autoprofit.domain.vehicle_state import VehicleState


def test_month_bounds() -> None:
    a, b = month_bounds(2026, 2)
    assert a == date(2026, 2, 1)
    assert b == date(2026, 2, 28)


def test_month_bounds_invalid() -> None:
    with pytest.raises(ValueError):
        month_bounds(2026, 13)


def test_state_at_end_of_day() -> None:
    tr = [
        SimpleNamespace(occurred_at=datetime(2026, 2, 5, 10, 0, tzinfo=timezone.utc), to_state=VehicleState.em_preparacao.value),
        SimpleNamespace(occurred_at=datetime(2026, 2, 10, 10, 0, tzinfo=timezone.utc), to_state=VehicleState.disponivel.value),
    ]
    assert state_at_end_of_day(tr, date(2026, 2, 4)) == VehicleState.rascunho.value
    assert state_at_end_of_day(tr, date(2026, 2, 5)) == VehicleState.em_preparacao.value
    assert state_at_end_of_day(tr, date(2026, 2, 10)) == VehicleState.disponivel.value


def test_eligible_days_full_month_disponivel() -> None:
    stock = datetime(2026, 2, 1, 8, 0, tzinfo=timezone.utc)
    tr = [
        SimpleNamespace(occurred_at=datetime(2026, 2, 1, 9, 0, tzinfo=timezone.utc), to_state=VehicleState.disponivel.value),
    ]
    n = eligible_days_in_month(stock_start_at=stock, transitions_asc=tr, year=2026, month=2)
    assert n == 28


def test_eligible_days_respects_stock_start_mid_month() -> None:
    stock = datetime(2026, 2, 15, 8, 0, tzinfo=timezone.utc)
    tr = [
        SimpleNamespace(occurred_at=datetime(2026, 2, 15, 9, 0, tzinfo=timezone.utc), to_state=VehicleState.disponivel.value),
    ]
    n = eligible_days_in_month(stock_start_at=stock, transitions_asc=tr, year=2026, month=2)
    assert n == 14


def test_eligible_days_none_without_stock_start() -> None:
    assert eligible_days_in_month(stock_start_at=None, transitions_asc=[], year=2026, month=1) == 0


def test_stock_start_calendar_date_naive() -> None:
    d = stock_start_calendar_date(datetime(2026, 1, 15, 12, 0))
    assert d == date(2026, 1, 15)


def test_end_of_day_utc() -> None:
    e = end_of_day_utc(date(2026, 6, 30))
    assert e.tzinfo == timezone.utc
    assert e.month == 6 and e.day == 30
