"""Utilitários de calendário (competência mensal)."""

from __future__ import annotations

import calendar
from datetime import date


def add_calendar_months(d: date, months: int) -> date:
    """Soma meses mantendo o dia quando possível (ex.: 31 jan + 1 mês → último dia de fev)."""
    if months == 0:
        return d
    m0 = d.month - 1 + months
    y = d.year + m0 // 12
    m = m0 % 12 + 1
    last = calendar.monthrange(y, m)[1]
    day = min(d.day, last)
    return date(y, m, day)
