"""Rateio mensal de custos da loja por dias em estoque (Épico G / PRD 8.2)."""

from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta, timezone
from typing import Protocol

from bee_autoprofit.domain.vehicle_state import VehicleState


class HasTransition(Protocol):
    occurred_at: datetime
    to_state: str


def month_bounds(year: int, month: int) -> tuple[date, date]:
    if month < 1 or month > 12:
        raise ValueError("Mês inválido.")
    last = calendar.monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last)


def end_of_day_utc(d: date) -> datetime:
    return datetime(d.year, d.month, d.day, 23, 59, 59, 999999, tzinfo=timezone.utc)


def stock_start_calendar_date(stock_start_at: datetime) -> date:
    if stock_start_at.tzinfo is None:
        return stock_start_at.replace(tzinfo=timezone.utc).date()
    return stock_start_at.astimezone(timezone.utc).date()


def state_at_end_of_day(transitions_asc: list[HasTransition], day: date) -> str:
    """Estado ao fim do dia civil (UTC), reaplicando transições em ordem cronológica."""
    day_end = end_of_day_utc(day)
    state = VehicleState.rascunho.value
    for tr in transitions_asc:
        if tr.occurred_at <= day_end:
            state = tr.to_state
        else:
            break
    return state


_COUNTABLE_STATES = frozenset({VehicleState.em_preparacao.value, VehicleState.disponivel.value})


def is_operational_stock_day_state(state: str) -> bool:
    """Conta para rateio: em preparação ou disponível (PRD 8.2)."""
    return state in _COUNTABLE_STATES


def eligible_days_in_month(
    *,
    stock_start_at: datetime | None,
    transitions_asc: list[HasTransition],
    year: int,
    month: int,
) -> int:
    if stock_start_at is None:
        return 0
    start_d, end_d = month_bounds(year, month)
    ss = stock_start_calendar_date(stock_start_at)
    n = 0
    d = start_d
    while d <= end_d:
        if d >= ss:
            st = state_at_end_of_day(transitions_asc, d)
            if is_operational_stock_day_state(st):
                n += 1
        d = d + timedelta(days=1)
    return n
