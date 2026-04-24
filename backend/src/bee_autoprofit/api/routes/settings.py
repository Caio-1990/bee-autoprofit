from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.api.deps import get_db_with_tenant, require_capability
from bee_autoprofit.api.schemas.sales_h import TenantSalesSettingsOut, TenantSalesSettingsPatch
from bee_autoprofit.application import tenant_sales_settings_service
from bee_autoprofit.domain.capabilities import Capability
from bee_autoprofit.infrastructure.models.user import User

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/sales", response_model=TenantSalesSettingsOut)
async def get_sales_settings(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.SETTINGS_READ.value))],
) -> TenantSalesSettingsOut:
    row = await tenant_sales_settings_service.get_settings(session, tenant_id=current.tenant_id)
    if row is None:
        return TenantSalesSettingsOut(
            tenant_id=current.tenant_id,
            commission_sale_percent=None,
            commission_profit_percent=None,
            goal_monthly_revenue=None,
            goal_monthly_profit=None,
        )
    return TenantSalesSettingsOut(
        tenant_id=row.tenant_id,
        commission_sale_percent=row.commission_sale_percent,
        commission_profit_percent=row.commission_profit_percent,
        goal_monthly_revenue=row.goal_monthly_revenue,
        goal_monthly_profit=row.goal_monthly_profit,
    )


@router.patch("/sales", response_model=TenantSalesSettingsOut)
async def patch_sales_settings(
    body: TenantSalesSettingsPatch,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.SETTINGS_WRITE.value))],
) -> TenantSalesSettingsOut:
    patch = body.model_dump(exclude_unset=True)
    if not patch:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nenhum campo para atualizar.")
    try:
        row = await tenant_sales_settings_service.patch_settings(session, user=current, patch=patch)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    return TenantSalesSettingsOut(
        tenant_id=row.tenant_id,
        commission_sale_percent=row.commission_sale_percent,
        commission_profit_percent=row.commission_profit_percent,
        goal_monthly_revenue=row.goal_monthly_revenue,
        goal_monthly_profit=row.goal_monthly_profit,
    )
