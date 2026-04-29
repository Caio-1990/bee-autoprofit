"""Totais de custos diretos / CMV por veículo (Épico F)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.application import vehicle_service
from bee_autoprofit.domain.capabilities import VehicleScope
from bee_autoprofit.domain.finance import FinancialEntryType
from bee_autoprofit.infrastructure.models.allocation_line import AllocationLine
from bee_autoprofit.infrastructure.models.allocation_run import AllocationRun
from bee_autoprofit.infrastructure.models.financial_entry import FinancialEntry
from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.infrastructure.models.vehicle import Vehicle
from bee_autoprofit.infrastructure.models.vehicle_cost_category import VehicleCostCategory


@dataclass(frozen=True)
class CmvCategoryLine:
    vehicle_cost_category_id: UUID | None
    slug: str
    name: str
    total: Decimal


@dataclass(frozen=True)
class VehicleCmvSummary:
    vehicle_id: UUID
    purchase_amount_cadastro: Decimal | None
    total_despesas_lançamentos: Decimal
    by_category: list[CmvCategoryLine]
    cmv_total: Decimal


_NOTA_CMV = (
    "cmv_total = valor de compra no cadastro do veículo (se existir) + soma das despesas "
    "ligadas ao veículo. Evite duplicar a compra: ou regista no campo de compra do veículo "
    "ou como lançamento na categoria «compra», não ambos."
)


def cmv_nota() -> str:
    return _NOTA_CMV


def _visible_vehicle(user: User, vehicle: Vehicle) -> bool:
    if user.vehicle_scope != VehicleScope.assigned.value:
        return True
    return vehicle.assigned_user_id == user.id


async def batch_cmv_total(
    session: AsyncSession,
    *,
    user: User,
    vehicle_ids: list[UUID],
) -> dict[UUID, Decimal]:
    """
    Soma (compra + despesas no veículo) alinhada a `vehicle_cmv_summary`,
    com menos round-trips.
    """
    if not vehicle_ids:
        return {}
    q = select(Vehicle).where(
        Vehicle.tenant_id == user.tenant_id,
        Vehicle.id.in_(vehicle_ids),
    )
    rows = list((await session.execute(q)).scalars().all())
    visible: dict[UUID, Vehicle] = {v.id: v for v in rows if _visible_vehicle(user, v)}
    if not visible:
        return {}
    ids = list(visible.keys())
    stmt = (
        select(FinancialEntry.vehicle_id, func.coalesce(func.sum(FinancialEntry.amount), 0))
        .where(
            FinancialEntry.tenant_id == user.tenant_id,
            FinancialEntry.vehicle_id.in_(ids),
            FinancialEntry.tipo == FinancialEntryType.despesa.value,
        )
        .group_by(FinancialEntry.vehicle_id)
    )
    exp_by: dict[UUID, Decimal] = {
        vid: Decimal(s) for vid, s in (await session.execute(stmt)).all()
    }
    out: dict[UUID, Decimal] = {}
    for vid, v in visible.items():
        base = v.purchase_amount if v.purchase_amount is not None else Decimal("0")
        out[vid] = (base + exp_by.get(vid, Decimal("0"))).quantize(Decimal("0.01"))
    return out


async def vehicle_cmv_summary(
    session: AsyncSession,
    *,
    user: User,
    vehicle_id: UUID,
) -> VehicleCmvSummary | None:
    v = await vehicle_service.get_vehicle_for_user(session, user=user, vehicle_id=vehicle_id)
    if v is None:
        return None

    stmt = (
        select(
            FinancialEntry.vehicle_cost_category_id,
            func.coalesce(func.sum(FinancialEntry.amount), 0),
        )
        .where(
            FinancialEntry.tenant_id == user.tenant_id,
            FinancialEntry.vehicle_id == vehicle_id,
            FinancialEntry.tipo == FinancialEntryType.despesa.value,
        )
        .group_by(FinancialEntry.vehicle_cost_category_id)
    )
    agg = list((await session.execute(stmt)).all())

    total_entries = Decimal("0")
    lines: list[CmvCategoryLine] = []
    for cat_id, subtotal in agg:
        st = Decimal(subtotal)
        total_entries += st
        if cat_id is None:
            lines.append(
                CmvCategoryLine(
                    vehicle_cost_category_id=None,
                    slug="sem_categoria",
                    name="Sem categoria (legado)",
                    total=st,
                )
            )
            continue
        cat = await session.get(VehicleCostCategory, cat_id)
        if cat is None or cat.tenant_id != user.tenant_id:
            lines.append(
                CmvCategoryLine(
                    vehicle_cost_category_id=cat_id,
                    slug="desconhecida",
                    name="Categoria removida ou inacessível",
                    total=st,
                )
            )
            continue
        lines.append(
            CmvCategoryLine(
                vehicle_cost_category_id=cat.id,
                slug=cat.slug,
                name=cat.name,
                total=st,
            )
        )

    lines.sort(key=lambda x: (x.slug == "sem_categoria", x.name))

    base = v.purchase_amount if v.purchase_amount is not None else Decimal("0")
    cmv_total = base + total_entries

    return VehicleCmvSummary(
        vehicle_id=vehicle_id,
        purchase_amount_cadastro=v.purchase_amount,
        total_despesas_lançamentos=total_entries,
        by_category=lines,
        cmv_total=cmv_total,
    )


@dataclass(frozen=True)
class VehicleMinSalePrice:
    vehicle_id: UUID
    purchase_amount_cadastro: Decimal
    direct_costs_total: Decimal
    cmv_total: Decimal
    allocated_total: Decimal
    total_cost: Decimal
    breakeven_price: Decimal
    min_price_5pct_margin: Decimal
    margin_percent_used: Decimal
    reference_fipe_price: Decimal | None
    fipe_vs_cost_delta: Decimal | None


def _price_with_margin(total_cost: Decimal, margin_percent: Decimal) -> Decimal:
    mp = Decimal(margin_percent)
    if mp <= 0:
        return total_cost.quantize(Decimal("0.01"))
    factor = Decimal("1") - (mp / Decimal("100"))
    if factor <= 0:
        factor = Decimal("0.01")
    return (total_cost / factor).quantize(Decimal("0.01"))


async def batch_allocated_total(
    session: AsyncSession,
    *,
    user: User,
    vehicle_ids: list[UUID],
) -> dict[UUID, Decimal]:
    if not vehicle_ids:
        return {}
    stmt = (
        select(
            AllocationLine.vehicle_id,
            func.coalesce(func.sum(AllocationLine.allocated_amount), 0),
        )
        .join(AllocationRun, AllocationLine.allocation_run_id == AllocationRun.id)
        .where(
            AllocationLine.tenant_id == user.tenant_id,
            AllocationLine.vehicle_id.in_(vehicle_ids),
            AllocationRun.tenant_id == user.tenant_id,
        )
        .group_by(AllocationLine.vehicle_id)
    )
    return {
        vid: Decimal(value).quantize(Decimal("0.01"))
        for vid, value in (await session.execute(stmt)).all()
    }


async def vehicle_min_sale_price(
    session: AsyncSession,
    *,
    user: User,
    vehicle_id: UUID,
) -> VehicleMinSalePrice | None:
    """
    Preço mínimo sugerido de venda: CMV + rateio acumulado.
    breakeven = total_cost.
    min_price_5pct_margin usa margem configurada na ficha do veículo.
    """
    v = await vehicle_service.get_vehicle_for_user(session, user=user, vehicle_id=vehicle_id)
    if v is None:
        return None

    cmv = await vehicle_cmv_summary(session, user=user, vehicle_id=vehicle_id)
    if cmv is None:
        return None

    alloc_map = await batch_allocated_total(session, user=user, vehicle_ids=[vehicle_id])
    allocated_total = alloc_map.get(vehicle_id, Decimal("0.00")).quantize(Decimal("0.01"))

    total_cost = (cmv.cmv_total + allocated_total).quantize(Decimal("0.01"))
    breakeven = total_cost
    margin_percent = Decimal(v.min_sale_margin_percent or Decimal("5.00")).quantize(
        Decimal("0.01")
    )
    min_5pct = _price_with_margin(total_cost, margin_percent) if total_cost > 0 else Decimal("0")

    fipe_delta: Decimal | None = None
    if v.reference_fipe_price is not None:
        fipe_delta = (Decimal(v.reference_fipe_price) - total_cost).quantize(Decimal("0.01"))

    purchase_amount = Decimal(v.purchase_amount or Decimal("0")).quantize(Decimal("0.01"))
    direct_costs_total = (Decimal(cmv.cmv_total) - purchase_amount).quantize(Decimal("0.01"))

    return VehicleMinSalePrice(
        vehicle_id=vehicle_id,
        purchase_amount_cadastro=purchase_amount,
        direct_costs_total=direct_costs_total,
        cmv_total=cmv.cmv_total,
        allocated_total=allocated_total,
        total_cost=total_cost,
        breakeven_price=breakeven,
        min_price_5pct_margin=min_5pct,
        margin_percent_used=margin_percent,
        reference_fipe_price=(
            Decimal(v.reference_fipe_price).quantize(Decimal("0.01"))
            if v.reference_fipe_price is not None
            else None
        ),
        fipe_vs_cost_delta=fipe_delta,
    )
