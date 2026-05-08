"""Veículos: CRUD, âmbito por utilizador, transições e stock_start (Épico D)."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.domain.capabilities import VehicleScope
from bee_autoprofit.domain.vehicle_state import (
    VehicleState,
    is_transition_allowed,
    requires_preparation_reason,
)
from bee_autoprofit.infrastructure.models.allocation_line import AllocationLine
from bee_autoprofit.infrastructure.models.sale import Sale
from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.infrastructure.models.vehicle import Vehicle
from bee_autoprofit.infrastructure.models.vehicle_state_transition import VehicleStateTransition

_FIPE_CODIGO = re.compile(r"^\d{6}-\d$")


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _visible_under_scope(user: User, vehicle: Vehicle) -> bool:
    if user.vehicle_scope != VehicleScope.assigned.value:
        return True
    return vehicle.assigned_user_id == user.id


async def list_vehicles(session: AsyncSession, *, user: User) -> list[Vehicle]:
    q = (
        select(Vehicle)
        .where(Vehicle.tenant_id == user.tenant_id)
        .order_by(Vehicle.updated_at.desc())
    )
    result = await session.execute(q)
    rows = list(result.scalars().all())
    if user.vehicle_scope == VehicleScope.assigned.value:
        return [v for v in rows if _visible_under_scope(user, v)]
    return rows


async def get_vehicle_for_user(
    session: AsyncSession, *, user: User, vehicle_id: UUID
) -> Vehicle | None:
    v = await session.get(Vehicle, vehicle_id)
    if v is None or v.tenant_id != user.tenant_id:
        return None
    if not _visible_under_scope(user, v):
        return None
    return v


def _normalize_fipe_codigo(raw: str | None) -> str | None:
    if raw is None:
        return None
    s = str(raw).strip()
    if not s:
        return None
    if not _FIPE_CODIGO.match(s):
        raise ValueError("Código FIPE inválido (use o formato 000000-0).")
    return s


async def create_vehicle(
    session: AsyncSession,
    *,
    user: User,
    brand: str,
    model: str,
    model_year: int | None,
    plate: str | None,
    purchase_amount: Decimal | None,
    planned_sale_price: Decimal | None = None,
    assigned_user_id: UUID | None,
    notes: str | None,
    fipe_codigo: str | None = None,
    reference_fipe_price: Decimal | None = None,
    fipe_reference_month: str | None = None,
    min_sale_margin_percent: Decimal = Decimal("5.00"),
    mileage_km: int | None = None,
    color: str | None = None,
    fuel_type: str | None = None,
    transmission: str | None = None,
    external_reference: str | None = None,
) -> Vehicle:
    if assigned_user_id is not None:
        assignee = await session.get(User, assigned_user_id)
        if assignee is None or assignee.tenant_id != user.tenant_id:
            raise ValueError("Utilizador atribuído inválido para esta loja.")

    now = _utcnow()
    fc = _normalize_fipe_codigo(fipe_codigo)
    frm = str(fipe_reference_month).strip() if fipe_reference_month else None
    if frm == "":
        frm = None
    v = Vehicle(
        tenant_id=user.tenant_id,
        brand=brand.strip(),
        model=model.strip(),
        model_year=model_year,
        plate=plate.strip() if plate else None,
        purchase_amount=purchase_amount,
        planned_sale_price=planned_sale_price,
        fipe_codigo=fc,
        reference_fipe_price=reference_fipe_price,
        fipe_reference_month=frm,
        min_sale_margin_percent=min_sale_margin_percent,
        state=VehicleState.rascunho.value,
        stock_start_at=None,
        assigned_user_id=assigned_user_id,
        notes=notes,
        mileage_km=mileage_km,
        color=str(color).strip() if color else None,
        fuel_type=str(fuel_type).strip() if fuel_type else None,
        transmission=str(transmission).strip() if transmission else None,
        external_reference=str(external_reference).strip() if external_reference else None,
        created_at=now,
        updated_at=now,
    )
    session.add(v)
    await session.flush()
    return v


async def update_vehicle_fields(
    session: AsyncSession,
    *,
    vehicle: Vehicle,
    user: User,
    patch: dict,
) -> Vehicle:
    if "brand" in patch and patch["brand"] is not None:
        vehicle.brand = str(patch["brand"]).strip()
    if "model" in patch and patch["model"] is not None:
        vehicle.model = str(patch["model"]).strip()
    if "model_year" in patch:
        vehicle.model_year = patch["model_year"]
    if "plate" in patch:
        vehicle.plate = str(patch["plate"]).strip() if patch["plate"] else None
    if "purchase_amount" in patch:
        vehicle.purchase_amount = patch["purchase_amount"]
    if "planned_sale_price" in patch:
        vehicle.planned_sale_price = patch["planned_sale_price"]
    if "notes" in patch:
        vehicle.notes = patch["notes"]
    if "assigned_user_id" in patch:
        aid = patch["assigned_user_id"]
        if aid is None:
            vehicle.assigned_user_id = None
        else:
            assignee = await session.get(User, aid)
            if assignee is None or assignee.tenant_id != user.tenant_id:
                raise ValueError("Utilizador atribuído inválido para esta loja.")
            vehicle.assigned_user_id = aid
    if "fipe_codigo" in patch:
        vehicle.fipe_codigo = _normalize_fipe_codigo(patch.get("fipe_codigo"))
    if "reference_fipe_price" in patch:
        vehicle.reference_fipe_price = patch["reference_fipe_price"]
    if "fipe_reference_month" in patch:
        m = patch.get("fipe_reference_month")
        vehicle.fipe_reference_month = str(m).strip() if m else None
    if "min_sale_margin_percent" in patch and patch["min_sale_margin_percent"] is not None:
        vehicle.min_sale_margin_percent = patch["min_sale_margin_percent"]
    if "mileage_km" in patch:
        vehicle.mileage_km = patch["mileage_km"]
    if "color" in patch:
        vehicle.color = str(patch["color"]).strip() if patch["color"] else None
    if "fuel_type" in patch:
        vehicle.fuel_type = str(patch["fuel_type"]).strip() if patch["fuel_type"] else None
    if "transmission" in patch:
        vehicle.transmission = str(patch["transmission"]).strip() if patch["transmission"] else None
    if "external_reference" in patch:
        vehicle.external_reference = (
            str(patch["external_reference"]).strip() if patch["external_reference"] else None
        )
    if "imported_from" in patch:
        vehicle.imported_from = str(patch["imported_from"]).strip() if patch["imported_from"] else None

    vehicle.updated_at = _utcnow()
    await session.flush()
    return vehicle


async def transition_vehicle(
    session: AsyncSession,
    *,
    user: User,
    vehicle: Vehicle,
    to_state: str,
    reason: str | None,
) -> Vehicle:
    from_s = vehicle.state
    if not is_transition_allowed(from_s, to_state):
        raise ValueError("Transição de estado inválida.")
    if requires_preparation_reason(to_state):
        if reason is None or not str(reason).strip():
            raise ValueError("Motivo obrigatório para entrar em preparação.")

    now = _utcnow()
    if (
        from_s == VehicleState.rascunho.value
        and to_state in (VehicleState.em_preparacao.value, VehicleState.disponivel.value)
        and vehicle.stock_start_at is None
    ):
        vehicle.stock_start_at = now

    tr = VehicleStateTransition(
        tenant_id=vehicle.tenant_id,
        vehicle_id=vehicle.id,
        from_state=from_s,
        to_state=to_state,
        reason=str(reason).strip() if reason else None,
        actor_user_id=user.id,
        occurred_at=now,
    )
    session.add(tr)
    vehicle.state = to_state
    vehicle.updated_at = now
    await session.flush()
    return vehicle


async def list_transitions_for_vehicle(
    session: AsyncSession, *, vehicle_id: UUID, tenant_id: UUID
) -> list[VehicleStateTransition]:
    r = await session.execute(
        select(VehicleStateTransition)
        .where(
            VehicleStateTransition.vehicle_id == vehicle_id,
            VehicleStateTransition.tenant_id == tenant_id,
        )
        .order_by(VehicleStateTransition.occurred_at.asc())
    )
    return list(r.scalars().all())


async def delete_vehicle(session: AsyncSession, *, user: User, vehicle: Vehicle) -> None:
    """Apaga veículo se não houver venda nem linhas de rateio (preserva auditoria e FK RESTRICT)."""
    if vehicle.tenant_id != user.tenant_id:
        raise ValueError("Veículo inválido.")
    if not _visible_under_scope(user, vehicle):
        raise ValueError("Veículo fora do âmbito do utilizador.")

    n_sales = (
        await session.execute(
            select(func.count()).select_from(Sale).where(Sale.vehicle_id == vehicle.id),
        )
    ).scalar_one()
    if int(n_sales) > 0:
        raise ValueError("Não é possível apagar: existe venda registada para este veículo.")

    n_alloc = (
        await session.execute(
            select(func.count())
            .select_from(AllocationLine)
            .where(AllocationLine.vehicle_id == vehicle.id),
        )
    ).scalar_one()
    if int(n_alloc) > 0:
        raise ValueError(
            "Não é possível apagar: o veículo participou em rateios mensais (histórico).",
        )

    await session.delete(vehicle)
    await session.flush()


async def load_transitions_by_vehicle_ids(
    session: AsyncSession, *, vehicle_ids: list[UUID]
) -> dict[UUID, list[VehicleStateTransition]]:
    if not vehicle_ids:
        return {}
    r = await session.execute(
        select(VehicleStateTransition)
        .where(VehicleStateTransition.vehicle_id.in_(vehicle_ids))
        .order_by(VehicleStateTransition.occurred_at.asc())
    )
    out: dict[UUID, list[VehicleStateTransition]] = {}
    for row in r.scalars().all():
        out.setdefault(row.vehicle_id, []).append(row)
    return out
