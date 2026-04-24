"""Rentabilidade por venda (Épico K1) — lucro bruto ≈ venda − CMV no período de competência da venda."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.application import vehicle_cmv_service, vehicle_service
from bee_autoprofit.application.vehicle_kpis import compute_vehicle_temporal_metrics
from bee_autoprofit.domain.capabilities import VehicleScope
from bee_autoprofit.domain.vehicle_fipe_compare import fipe_fields_for_sale
from bee_autoprofit.infrastructure.models.sale import Sale
from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.infrastructure.models.vehicle import Vehicle


class ProfitabilitySort(StrEnum):
    profit_desc = "profit_desc"
    profit_asc = "profit_asc"
    margin_desc = "margin_desc"
    margin_asc = "margin_asc"
    date_desc = "date_desc"
    date_asc = "date_asc"


@dataclass(frozen=True)
class SoldVehicleProfitRow:
    sale_id: UUID
    vehicle_id: UUID
    brand: str
    model: str
    model_year: int | None
    plate: str | None
    sale_competence_date: date
    total_sale_amount: Decimal
    cmv_total: Decimal
    gross_profit: Decimal
    margin_percent_on_sale: Decimal | None
    stock_seconds: float | None
    # J2: referência FIPE no cadastro do veículo
    reference_fipe_price: Decimal | None
    fipe_reference_month: str | None
    delta_venda_vs_fipe: Decimal | None
    percent_venda_sobre_fipe: Decimal | None
    fipe_position_label: str | None


def _visible_vehicle(user: User, vehicle: Vehicle) -> bool:
    if user.vehicle_scope != VehicleScope.assigned.value:
        return True
    return vehicle.assigned_user_id == user.id


def _margin_pct(sale: Decimal, gross: Decimal) -> Decimal | None:
    if sale <= 0:
        return None
    return (gross / sale * Decimal("100")).quantize(Decimal("0.01"))


def _apply_sort(
    rows: list[SoldVehicleProfitRow], sort: ProfitabilitySort
) -> list[SoldVehicleProfitRow]:
    def key_profit(r: SoldVehicleProfitRow) -> tuple[Decimal, date, UUID]:
        return (r.gross_profit, r.sale_competence_date, r.sale_id)

    def key_margin(r: SoldVehicleProfitRow) -> tuple[Decimal, date, UUID]:
        m = r.margin_percent_on_sale
        mkey = m if m is not None else Decimal("-999999")
        return (mkey, r.sale_competence_date, r.sale_id)

    def key_date(r: SoldVehicleProfitRow) -> tuple[date, UUID]:
        return (r.sale_competence_date, r.sale_id)

    if sort in (ProfitabilitySort.profit_desc, ProfitabilitySort.profit_asc):
        srt = sort == ProfitabilitySort.profit_desc
        return sorted(rows, key=key_profit, reverse=srt)
    if sort in (ProfitabilitySort.margin_desc, ProfitabilitySort.margin_asc):
        srt = sort == ProfitabilitySort.margin_desc
        return sorted(rows, key=key_margin, reverse=srt)
    srt = sort == ProfitabilitySort.date_desc
    return sorted(rows, key=key_date, reverse=srt)


async def list_sold_profitability(
    session: AsyncSession,
    *,
    user: User,
    date_from: date,
    date_to: date,
    sort: ProfitabilitySort = ProfitabilitySort.profit_desc,
) -> list[SoldVehicleProfitRow]:
    q = (
        select(Sale, Vehicle)
        .join(Vehicle, Sale.vehicle_id == Vehicle.id)
        .where(
            Sale.tenant_id == user.tenant_id,
            Vehicle.tenant_id == user.tenant_id,
            Sale.sale_competence_date >= date_from,
            Sale.sale_competence_date <= date_to,
        )
        .order_by(Sale.sale_competence_date.desc(), Sale.id)
    )
    result = (await session.execute(q)).all()
    pairs: list[tuple[Sale, Vehicle]] = [
        (s, v) for s, v in result if _visible_vehicle(user, v)
    ]
    if not pairs:
        return []

    vids = [v.id for _, v in pairs]
    cmv_map = await vehicle_cmv_service.batch_cmv_total(session, user=user, vehicle_ids=vids)
    tr_map = await vehicle_service.load_transitions_by_vehicle_ids(session, vehicle_ids=vids)

    rows: list[SoldVehicleProfitRow] = []
    for s, v in pairs:
        cmv = cmv_map.get(v.id)
        if cmv is None:
            # sem visibilidade no batch — salto (defensivo)
            continue
        tot = s.total_amount.quantize(Decimal("0.01"))
        gp = (tot - cmv).quantize(Decimal("0.01"))
        margin = _margin_pct(tot, gp)
        metrics = compute_vehicle_temporal_metrics(v, tr_map.get(v.id) or [], now=None)
        st_sec = None if metrics.seconds_total_operational is None else float(
            max(0.0, metrics.seconds_total_operational)
        )
        fipe = fipe_fields_for_sale(tot, v)
        rows.append(
            SoldVehicleProfitRow(
                sale_id=s.id,
                vehicle_id=v.id,
                brand=v.brand,
                model=v.model,
                model_year=v.model_year,
                plate=v.plate,
                sale_competence_date=s.sale_competence_date,
                total_sale_amount=tot,
                cmv_total=cmv,
                gross_profit=gp,
                margin_percent_on_sale=margin,
                stock_seconds=st_sec,
                reference_fipe_price=fipe.reference_fipe_price,
                fipe_reference_month=fipe.fipe_reference_month,
                delta_venda_vs_fipe=fipe.delta_venda_vs_fipe,
                percent_venda_sobre_fipe=fipe.percent_venda_sobre_fipe,
                fipe_position_label=fipe.fipe_position_label,
            )
        )
    return _apply_sort(rows, sort)
