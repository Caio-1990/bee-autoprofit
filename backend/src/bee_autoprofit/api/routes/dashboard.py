"""Épico K1 — dashboard principal (agregação)."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.api.deps import get_db_with_tenant, require_capabilities, require_capability
from bee_autoprofit.api.schemas.dashboard import (
    DashboardOverviewOut,
    InventoryValueSummaryOut,
    VehicleInventoryItemOut,
    VehicleProfitabilityListOut,
    VehicleProfitabilityRowOut,
)
from bee_autoprofit.api.schemas.finance import FinanceReportSummaryOut
from bee_autoprofit.api.schemas.sales_h import SalesMetricsOut
from bee_autoprofit.api.schemas.vehicles import TenantVehicleKpiOut
from bee_autoprofit.application import (
    finance_service,
    sale_service,
    vehicle_kpis,
    vehicle_service,
)
from bee_autoprofit.application.dashboard_profitability_service import (
    ProfitabilitySort,
    list_sold_profitability,
)
from bee_autoprofit.application.dashboard_service import get_inventory_value_summary
from bee_autoprofit.application.vehicle_cmv_service import cmv_nota
from bee_autoprofit.domain.capabilities import Capability
from bee_autoprofit.domain.finance import FinanceReportMode
from bee_autoprofit.infrastructure.models.user import User

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _today_utc() -> date:
    return datetime.now(UTC).date()


@router.get("/overview", response_model=DashboardOverviewOut)
async def dashboard_overview(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[
        User,
        Depends(
            require_capabilities(
                Capability.FINANCE_READ.value,
                Capability.VEHICLES_READ.value,
            )
        ),
    ],
    mode: Annotated[
        FinanceReportMode,
        Query(description="caixa: data_pagamento; competencia: data_competencia"),
    ],
    date_from: Annotated[date, Query(description="Início do intervalo financeiro (inclusivo)")],
    date_to: Annotated[date, Query(description="Fim do intervalo financeiro (inclusivo)")],
    sales_year: Annotated[
        int | None,
        Query(ge=2000, le=2100, description="Ano do bloco vendas"),
    ] = None,
    sales_month: Annotated[
        int | None,
        Query(ge=1, le=12, description="Mês do bloco vendas"),
    ] = None,
) -> DashboardOverviewOut:
    try:
        mode_o, d0, d1, rec, desp, saldo, n = await finance_service.report_summary(
            session,
            user=current,
            mode=mode,
            date_from=date_from,
            date_to=date_to,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e

    if mode_o == FinanceReportMode.caixa:
        mode_label = "Fluxo de caixa — totais por data_pagamento (movimentação efetiva)."
    else:
        mode_label = "Competência — totais por data_competencia (fato gerador económico)."

    finance_block = FinanceReportSummaryOut(
        mode=mode_o,
        mode_label=mode_label,
        date_from=d0,
        date_to=d1,
        total_receitas=rec,
        total_despesas=desp,
        saldo=saldo,
        lançamentos_considerados=n,
    )

    vehicles = await vehicle_service.list_vehicles(session, user=current)
    vids = [v.id for v in vehicles]
    by_v = await vehicle_service.load_transitions_by_vehicle_ids(session, vehicle_ids=vids)
    vk_summary = vehicle_kpis.aggregate_tenant_kpis(vehicles, by_v, user=current)
    vehicle_block = TenantVehicleKpiOut(
        vehicles_considered=vk_summary.vehicles_considered,
        sold_count=vk_summary.sold_count,
        cancelled_count=vk_summary.cancelled_count,
        in_pipeline_with_stock=vk_summary.in_pipeline_with_stock,
        avg_seconds_total_operational_sold=vk_summary.avg_seconds_total_operational_sold,
        avg_seconds_in_preparation_sold=vk_summary.avg_seconds_in_preparation_sold,
        avg_seconds_disponivel_sold=vk_summary.avg_seconds_disponivel_sold,
        vehicles_com_referencia_fipe=vk_summary.vehicles_com_referencia_fipe,
        vehicles_com_codigo_fipe=vk_summary.vehicles_com_codigo_fipe,
    )

    today = _today_utc()
    sy = sales_year if sales_year is not None else today.year
    sm = sales_month if sales_month is not None else today.month
    n_sales, total_sales, total_comm, grev, gprof = await sale_service.sales_metrics(
        session,
        user=current,
        year=sy,
        month=sm,
    )
    sales_block = SalesMetricsOut(
        calendar_year=sy,
        calendar_month=sm,
        sales_count=n_sales,
        total_sales_amount=total_sales,
        total_commission_in_month=total_comm,
        goal_monthly_revenue=grev,
        goal_monthly_profit=gprof,
    )

    return DashboardOverviewOut(
        finance_report=finance_block,
        vehicle_kpis=vehicle_block,
        sales_calendar=sales_block,
    )


@router.get("/inventory-value", response_model=InventoryValueSummaryOut)
async def dashboard_inventory_value(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.DASHBOARD_VIEW.value))],
) -> InventoryValueSummaryOut:
    """
    Épico Q: totais de valor de stock (não vendido): preço planejado ou custo total vs referências FIPE.
    """
    data = await get_inventory_value_summary(session, user=current)
    return InventoryValueSummaryOut(
        total_planned_value=data.total_planned_value,
        total_fipe_value=data.total_fipe_value,
        difference=data.difference,
        difference_percentage=data.difference_percentage,
        vehicle_count=data.vehicle_count,
        vehicles_without_planned_price=data.vehicles_without_planned_price,
        breakdown=[
            VehicleInventoryItemOut(
                vehicle_id=row.vehicle_id,
                plate=row.plate,
                brand=row.brand,
                model=row.model,
                planned_sale_price=row.planned_sale_price,
                fipe_price=row.fipe_price,
                total_cost=row.total_cost,
                using_cost_as_fallback=row.using_cost_as_fallback,
            )
            for row in data.breakdown
        ],
    )


@router.get("/vehicle-profitability", response_model=VehicleProfitabilityListOut)
async def dashboard_vehicle_profitability(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[
        User,
        Depends(
            require_capabilities(
                Capability.FINANCE_READ.value,
                Capability.VEHICLES_READ.value,
            )
        ),
    ],
    date_from: Annotated[date, Query(description="Início (competência da venda, inclusivo)")],
    date_to: Annotated[date, Query(description="Fim (competência da venda, inclusivo)")],
    sort: Annotated[ProfitabilitySort, Query()] = ProfitabilitySort.profit_desc,
) -> VehicleProfitabilityListOut:
    if date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="date_from não pode ser posterior a date_to.",
        )
    rows = await list_sold_profitability(
        session,
        user=current,
        date_from=date_from,
        date_to=date_to,
        sort=sort,
    )
    return VehicleProfitabilityListOut(
        date_from=date_from,
        date_to=date_to,
        sort=sort.value,
        rows=[
            VehicleProfitabilityRowOut(
                sale_id=r.sale_id,
                vehicle_id=r.vehicle_id,
                brand=r.brand,
                model=r.model,
                model_year=r.model_year,
                plate=r.plate,
                sale_competence_date=r.sale_competence_date,
                total_sale_amount=r.total_sale_amount,
                cmv_total=r.cmv_total,
                gross_profit=r.gross_profit,
                margin_percent_on_sale=r.margin_percent_on_sale,
                stock_seconds=r.stock_seconds,
                reference_fipe_price=r.reference_fipe_price,
                fipe_reference_month=r.fipe_reference_month,
                delta_venda_vs_fipe=r.delta_venda_vs_fipe,
                percent_venda_sobre_fipe=r.percent_venda_sobre_fipe,
                fipe_position_label=r.fipe_position_label,
            )
            for r in rows
        ],
        nota=(
            "Período filtra pela data de competência de cada venda. "
            "cmv_total segue a mesma regra que o detalhe de veículo (compra + despesas no veículo). "
            + " "
            + cmv_nota()
        ),
    )
