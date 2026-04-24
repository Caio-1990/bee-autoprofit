"""KPIs temporais derivados do histórico (PRD 6.7, Épico D4)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID

from bee_autoprofit.domain.capabilities import VehicleScope
from bee_autoprofit.domain.vehicle_state import VehicleState
from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.infrastructure.models.vehicle import Vehicle
from bee_autoprofit.infrastructure.models.vehicle_state_transition import VehicleStateTransition


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class VehicleTemporalMetrics:
    vehicle_id: UUID
    state: str
    stock_start_at: datetime | None
    seconds_total_operational: float | None
    seconds_in_preparation: float
    seconds_disponivel: float
    excluded_from_operational_averages: bool


@dataclass(frozen=True)
class TenantVehicleKpiSummary:
    vehicles_considered: int
    sold_count: int
    cancelled_count: int
    in_pipeline_with_stock: int
    avg_seconds_total_operational_sold: float | None
    avg_seconds_in_preparation_sold: float | None
    avg_seconds_disponivel_sold: float | None
    vehicles_com_referencia_fipe: int
    vehicles_com_codigo_fipe: int


def _visible_under_scope(user: User, vehicle: Vehicle) -> bool:
    if user.vehicle_scope != VehicleScope.assigned.value:
        return True
    return vehicle.assigned_user_id == user.id


def _sold_at_from_transitions(transitions: list[VehicleStateTransition]) -> datetime | None:
    for tr in transitions:
        if tr.to_state == VehicleState.vendido.value:
            return tr.occurred_at
    return None


def compute_vehicle_temporal_metrics(
    vehicle: Vehicle,
    transitions: list[VehicleStateTransition],
    *,
    now: datetime | None = None,
) -> VehicleTemporalMetrics:
    """Calcula durações a partir de `created_at`, estado inicial rascunho e transições ordenadas."""
    end_now = now or _utcnow()
    if vehicle.state == VehicleState.cancelado.value:
        return VehicleTemporalMetrics(
            vehicle_id=vehicle.id,
            state=vehicle.state,
            stock_start_at=vehicle.stock_start_at,
            seconds_total_operational=None,
            seconds_in_preparation=0.0,
            seconds_disponivel=0.0,
            excluded_from_operational_averages=True,
        )

    tr_sorted = sorted(transitions, key=lambda t: t.occurred_at)
    events: list[tuple[datetime, str]] = [(vehicle.created_at, VehicleState.rascunho.value)]
    for tr in tr_sorted:
        events.append((tr.occurred_at, tr.to_state))

    stock_start = vehicle.stock_start_at
    if stock_start is None:
        for tr in tr_sorted:
            if tr.from_state == VehicleState.rascunho.value and tr.to_state in (
                VehicleState.em_preparacao.value,
                VehicleState.disponivel.value,
            ):
                stock_start = tr.occurred_at
                break

    sold_at = _sold_at_from_transitions(tr_sorted)
    if vehicle.state == VehicleState.vendido.value and sold_at is None and tr_sorted:
        sold_at = tr_sorted[-1].occurred_at

    if stock_start is None:
        return VehicleTemporalMetrics(
            vehicle_id=vehicle.id,
            state=vehicle.state,
            stock_start_at=None,
            seconds_total_operational=None,
            seconds_in_preparation=0.0,
            seconds_disponivel=0.0,
            excluded_from_operational_averages=False,
        )

    end_op = sold_at if sold_at is not None else end_now
    total_op = max(0.0, (end_op - stock_start).total_seconds())

    prep = 0.0
    disp = 0.0
    for i in range(len(events) - 1):
        t0, s0 = events[i]
        t1, _ = events[i + 1]
        seg_start = max(t0, stock_start)
        seg_end = min(t1, end_op)
        if seg_start >= seg_end:
            continue
        dur = (seg_end - seg_start).total_seconds()
        if s0 == VehicleState.em_preparacao.value:
            prep += dur
        elif s0 == VehicleState.disponivel.value:
            disp += dur

    return VehicleTemporalMetrics(
        vehicle_id=vehicle.id,
        state=vehicle.state,
        stock_start_at=stock_start,
        seconds_total_operational=total_op,
        seconds_in_preparation=prep,
        seconds_disponivel=disp,
        excluded_from_operational_averages=False,
    )


def aggregate_tenant_kpis(
    vehicles: list[Vehicle],
    transitions_by_vehicle: dict[UUID, list[VehicleStateTransition]],
    *,
    user: User,
    now: datetime | None = None,
) -> TenantVehicleKpiSummary:
    """Médias apenas sobre veículos vendidos; cancelados excluídos (PRD 6.7)."""
    end_now = now or _utcnow()
    visible = [v for v in vehicles if _visible_under_scope(user, v)]

    sold_total: list[float] = []
    sold_prep: list[float] = []
    sold_disp: list[float] = []
    sold_count = 0
    cancelled_count = 0
    in_pipeline = 0
    com_ref_fipe = 0
    com_cod_fipe = 0

    for v in visible:
        if v.reference_fipe_price is not None:
            com_ref_fipe += 1
        if v.fipe_codigo:
            com_cod_fipe += 1
        trs = transitions_by_vehicle.get(v.id, [])
        m = compute_vehicle_temporal_metrics(v, trs, now=end_now)
        if m.excluded_from_operational_averages:
            cancelled_count += 1
            continue
        if v.state == VehicleState.vendido.value and m.seconds_total_operational is not None:
            sold_count += 1
            sold_total.append(m.seconds_total_operational)
            sold_prep.append(m.seconds_in_preparation)
            sold_disp.append(m.seconds_disponivel)
        elif (
            v.stock_start_at is not None
            and v.state not in (VehicleState.vendido.value, VehicleState.cancelado.value)
        ):
            in_pipeline += 1

    def _avg(xs: list[float]) -> float | None:
        return sum(xs) / len(xs) if xs else None

    return TenantVehicleKpiSummary(
        vehicles_considered=len(visible),
        sold_count=sold_count,
        cancelled_count=cancelled_count,
        in_pipeline_with_stock=in_pipeline,
        avg_seconds_total_operational_sold=_avg(sold_total),
        avg_seconds_in_preparation_sold=_avg(sold_prep),
        avg_seconds_disponivel_sold=_avg(sold_disp),
        vehicles_com_referencia_fipe=com_ref_fipe,
        vehicles_com_codigo_fipe=com_cod_fipe,
    )
