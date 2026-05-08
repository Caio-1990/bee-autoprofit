from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.api.deps import get_db_with_tenant, require_capabilities, require_capability
from bee_autoprofit.api.schemas.sales_h import (
    SaleOut,
    VehicleSaleCloseRequest,
    VehicleSaleCloseResponse,
)
from bee_autoprofit.api.schemas.vehicles import (
    TenantVehicleKpiOut,
    VehicleCmvCategoryLineOut,
    VehicleCmvSummaryOut,
    VehicleCreate,
    VehicleMinSalePriceOut,
    VehicleOut,
    VehicleStateTransitionOut,
    VehicleTransitionRequest,
    VehicleUpdate,
)
from bee_autoprofit.application import (
    sale_service,
    vehicle_cmv_service,
    vehicle_kpis,
    vehicle_service,
)
from bee_autoprofit.domain.capabilities import Capability, has_capability
from bee_autoprofit.infrastructure.models.user import User

router = APIRouter(prefix="/vehicles", tags=["vehicles"])


@router.get("/kpis", response_model=TenantVehicleKpiOut)
async def get_vehicle_kpis(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.VEHICLES_READ.value))],
) -> TenantVehicleKpiOut:
    vehicles = await vehicle_service.list_vehicles(session, user=current)
    vids = [v.id for v in vehicles]
    by_v = await vehicle_service.load_transitions_by_vehicle_ids(session, vehicle_ids=vids)
    summary = vehicle_kpis.aggregate_tenant_kpis(vehicles, by_v, user=current)
    return TenantVehicleKpiOut(
        vehicles_considered=summary.vehicles_considered,
        sold_count=summary.sold_count,
        cancelled_count=summary.cancelled_count,
        in_pipeline_with_stock=summary.in_pipeline_with_stock,
        avg_seconds_total_operational_sold=summary.avg_seconds_total_operational_sold,
        avg_seconds_in_preparation_sold=summary.avg_seconds_in_preparation_sold,
        avg_seconds_disponivel_sold=summary.avg_seconds_disponivel_sold,
        vehicles_com_referencia_fipe=summary.vehicles_com_referencia_fipe,
        vehicles_com_codigo_fipe=summary.vehicles_com_codigo_fipe,
    )


@router.get("", response_model=list[VehicleOut])
async def list_vehicles_route(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.VEHICLES_READ.value))],
) -> list[VehicleOut]:
    vehicles = await vehicle_service.list_vehicles(session, user=current)
    if not has_capability(current, Capability.FINANCE_READ.value):
        return vehicles
    vids = [v.id for v in vehicles]
    cmv_by = await vehicle_cmv_service.batch_cmv_total(session, user=current, vehicle_ids=vids)
    alloc_by = await vehicle_cmv_service.batch_allocated_total(
        session,
        user=current,
        vehicle_ids=vids,
    )
    out: list[VehicleOut] = []
    for v in vehicles:
        cmv = cmv_by.get(v.id)
        alloc = alloc_by.get(v.id, Decimal("0.00"))
        total_cost = (cmv + alloc) if cmv is not None else None
        min_sale = None
        if total_cost is not None:
            margin = Decimal(v.min_sale_margin_percent or Decimal("5.00"))
            if margin <= 0:
                min_sale = total_cost
            else:
                factor = Decimal("1") - (margin / Decimal("100"))
                if factor <= 0:
                    factor = Decimal("0.01")
                min_sale = (total_cost / factor).quantize(Decimal("0.01"))
        fipe_delta = (
            (Decimal(v.reference_fipe_price) - total_cost).quantize(Decimal("0.01"))
            if total_cost is not None and v.reference_fipe_price is not None
            else None
        )
        base = VehicleOut.model_validate(v)
        out.append(
            base.model_copy(
                update={
                    "min_sale_total_cost": total_cost,
                    "min_sale_price": min_sale,
                    "min_sale_fipe_delta": fipe_delta,
                }
            )
        )
    return out


@router.post("", response_model=VehicleOut, status_code=status.HTTP_201_CREATED)
async def create_vehicle_route(
    body: VehicleCreate,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.VEHICLES_WRITE.value))],
) -> VehicleOut:
    try:
        return await vehicle_service.create_vehicle(
            session,
            user=current,
            brand=body.brand,
            model=body.model,
            model_year=body.model_year,
            plate=body.plate,
            purchase_amount=body.purchase_amount,
            planned_sale_price=body.planned_sale_price,
            assigned_user_id=body.assigned_user_id,
            notes=body.notes,
            fipe_codigo=body.fipe_codigo,
            reference_fipe_price=body.reference_fipe_price,
            fipe_reference_month=body.fipe_reference_month,
            min_sale_margin_percent=body.min_sale_margin_percent,
            mileage_km=body.mileage_km,
            color=body.color,
            fuel_type=body.fuel_type,
            transmission=body.transmission,
            external_reference=body.external_reference,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.post(
    "/{vehicle_id}/sale",
    response_model=VehicleSaleCloseResponse,
    status_code=status.HTTP_201_CREATED,
)
async def close_vehicle_sale_route(
    vehicle_id: UUID,
    body: VehicleSaleCloseRequest,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.VEHICLES_WRITE.value))],
) -> VehicleSaleCloseResponse:
    try:
        result = await sale_service.close_sale(
            session,
            user=current,
            vehicle_id=vehicle_id,
            sale_competence_date=body.sale_competence_date,
            total_amount=body.total_amount,
            data_pagamento=body.data_pagamento,
            revenue_status=body.revenue_status.value,
            notes=body.notes,
            seller_user_id=body.seller_user_id,
            revenue_installments=body.revenue_installments,
            seller_employee_id=body.seller_employee_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    return VehicleSaleCloseResponse(
        sale=SaleOut.model_validate(result.sale),
        financial_entry_ids=result.financial_entry_ids,
    )


@router.get(
    "/{vehicle_id}/sale",
    response_model=SaleOut | None,
    summary="Venda associada ao veículo (se existir)",
)
async def get_vehicle_sale_route(
    vehicle_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.VEHICLES_READ.value))],
) -> SaleOut | None:
    v = await vehicle_service.get_vehicle_for_user(
        session, user=current, vehicle_id=vehicle_id
    )
    if v is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Veículo não encontrado.",
        )
    sale = await sale_service.get_sale_for_vehicle(
        session, user=current, vehicle_id=vehicle_id
    )
    if sale is None:
        return None
    return SaleOut.model_validate(sale)


@router.get("/{vehicle_id}/cmv-summary", response_model=VehicleCmvSummaryOut)
async def vehicle_cmv_summary_route(
    vehicle_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[
        User,
        Depends(
            require_capabilities(
                Capability.VEHICLES_READ.value,
                Capability.FINANCE_READ.value,
            )
        ),
    ],
) -> VehicleCmvSummaryOut:
    summary = await vehicle_cmv_service.vehicle_cmv_summary(
        session, user=current, vehicle_id=vehicle_id
    )
    if summary is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Veículo não encontrado.")
    return VehicleCmvSummaryOut(
        vehicle_id=summary.vehicle_id,
        purchase_amount_cadastro=summary.purchase_amount_cadastro,
        total_despesas_lançamentos=summary.total_despesas_lançamentos,
        by_category=[
            VehicleCmvCategoryLineOut(
                vehicle_cost_category_id=line.vehicle_cost_category_id,
                slug=line.slug,
                name=line.name,
                total=line.total,
            )
            for line in summary.by_category
        ],
        cmv_total=summary.cmv_total,
        nota=vehicle_cmv_service.cmv_nota(),
    )


@router.get("/{vehicle_id}/min-sale-price", response_model=VehicleMinSalePriceOut)
async def vehicle_min_sale_price_route(
    vehicle_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[
        User,
        Depends(
            require_capabilities(
                Capability.VEHICLES_READ.value,
                Capability.FINANCE_READ.value,
            )
        ),
    ],
) -> VehicleMinSalePriceOut:
    result = await vehicle_cmv_service.vehicle_min_sale_price(
        session, user=current, vehicle_id=vehicle_id
    )
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Veículo não encontrado.")
    return VehicleMinSalePriceOut(
        vehicle_id=result.vehicle_id,
        purchase_amount_cadastro=result.purchase_amount_cadastro,
        direct_costs_total=result.direct_costs_total,
        cmv_total=result.cmv_total,
        allocated_total=result.allocated_total,
        total_cost=result.total_cost,
        breakeven_price=result.breakeven_price,
        min_price_5pct_margin=result.min_price_5pct_margin,
        margin_percent_used=result.margin_percent_used,
        reference_fipe_price=result.reference_fipe_price,
        fipe_vs_cost_delta=result.fipe_vs_cost_delta,
    )


@router.get("/{vehicle_id}", response_model=VehicleOut)
async def get_vehicle_route(
    vehicle_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.VEHICLES_READ.value))],
) -> VehicleOut:
    v = await vehicle_service.get_vehicle_for_user(session, user=current, vehicle_id=vehicle_id)
    if v is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Veículo não encontrado.")
    return v


@router.patch("/{vehicle_id}", response_model=VehicleOut)
async def update_vehicle_route(
    vehicle_id: UUID,
    body: VehicleUpdate,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.VEHICLES_WRITE.value))],
) -> VehicleOut:
    v = await vehicle_service.get_vehicle_for_user(session, user=current, vehicle_id=vehicle_id)
    if v is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Veículo não encontrado.")
    patch = body.model_dump(exclude_unset=True)
    try:
        return await vehicle_service.update_vehicle_fields(
            session, vehicle=v, user=current, patch=patch
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.delete("/{vehicle_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_vehicle_route(
    vehicle_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.VEHICLES_WRITE.value))],
) -> None:
    v = await vehicle_service.get_vehicle_for_user(session, user=current, vehicle_id=vehicle_id)
    if v is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Veículo não encontrado.")
    try:
        await vehicle_service.delete_vehicle(session, user=current, vehicle=v)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.post("/{vehicle_id}/transition", response_model=VehicleOut)
async def transition_vehicle_route(
    vehicle_id: UUID,
    body: VehicleTransitionRequest,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.VEHICLES_WRITE.value))],
) -> VehicleOut:
    v = await vehicle_service.get_vehicle_for_user(session, user=current, vehicle_id=vehicle_id)
    if v is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Veículo não encontrado.")
    try:
        return await vehicle_service.transition_vehicle(
            session,
            user=current,
            vehicle=v,
            to_state=body.to_state,
            reason=body.reason,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.get("/{vehicle_id}/transitions", response_model=list[VehicleStateTransitionOut])
async def list_vehicle_transitions_route(
    vehicle_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.VEHICLES_READ.value))],
) -> list[VehicleStateTransitionOut]:
    v = await vehicle_service.get_vehicle_for_user(session, user=current, vehicle_id=vehicle_id)
    if v is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Veículo não encontrado.")
    rows = await vehicle_service.list_transitions_for_vehicle(
        session, vehicle_id=vehicle_id, tenant_id=current.tenant_id
    )
    return rows
