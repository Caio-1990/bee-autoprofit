"""KPIs temporais (lógica pura, sem BD)."""

import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest

from bee_autoprofit.application.vehicle_kpis import compute_vehicle_temporal_metrics
from bee_autoprofit.domain.vehicle_state import VehicleState


def _dt(h: int = 0) -> datetime:
    base = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    return base + timedelta(hours=h)


def test_sold_vehicle_operational_and_segments() -> None:
    vid = uuid.uuid4()
    v = MagicMock()
    v.id = vid
    v.created_at = _dt(0)
    v.state = VehicleState.vendido.value
    v.stock_start_at = _dt(1)

    trs = []
    for fs, ts, h in [
        ("rascunho", "disponivel", 1),
        ("disponivel", "em_preparacao", 3),
        ("em_preparacao", "disponivel", 5),
        ("disponivel", "vendido", 7),
    ]:
        t = MagicMock()
        t.from_state = fs
        t.to_state = ts
        t.occurred_at = _dt(h)
        trs.append(t)

    m = compute_vehicle_temporal_metrics(v, trs, now=_dt(10))
    assert m.seconds_total_operational == pytest.approx(6 * 3600.0)
    assert m.seconds_in_preparation == pytest.approx(2 * 3600.0)
    assert m.seconds_disponivel == pytest.approx(4 * 3600.0)


def test_cancelled_excluded() -> None:
    vid = uuid.uuid4()
    v = MagicMock()
    v.id = vid
    v.created_at = _dt(0)
    v.state = VehicleState.cancelado.value
    v.stock_start_at = None

    m = compute_vehicle_temporal_metrics(v, [], now=_dt(2))
    assert m.excluded_from_operational_averages is True
