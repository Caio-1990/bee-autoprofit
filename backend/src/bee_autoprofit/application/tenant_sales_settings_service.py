"""Definições de comissão e metas (Épico H2)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.infrastructure.models.tenant_sales_settings import TenantSalesSettings
from bee_autoprofit.infrastructure.models.user import User


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


async def get_settings(session: AsyncSession, *, tenant_id) -> TenantSalesSettings | None:
    r = await session.execute(select(TenantSalesSettings).where(TenantSalesSettings.tenant_id == tenant_id))
    return r.scalar_one_or_none()


def _validate_percent(name: str, v: Decimal | None) -> None:
    if v is None:
        return
    if v < 0 or v > 100:
        raise ValueError(f"{name} deve estar entre 0 e 100.")


async def patch_settings(session: AsyncSession, *, user: User, patch: dict) -> TenantSalesSettings:
    cur = await get_settings(session, tenant_id=user.tenant_id)

    sale = cur.commission_sale_percent if cur else None
    profit = cur.commission_profit_percent if cur else None
    grev = cur.goal_monthly_revenue if cur else None
    gprof = cur.goal_monthly_profit if cur else None

    if "commission_sale_percent" in patch:
        sale = patch["commission_sale_percent"]
    if "commission_profit_percent" in patch:
        profit = patch["commission_profit_percent"]
    if "goal_monthly_revenue" in patch:
        grev = patch["goal_monthly_revenue"]
    if "goal_monthly_profit" in patch:
        gprof = patch["goal_monthly_profit"]

    _validate_percent("Comissão % sobre venda", sale)
    _validate_percent("Comissão % sobre lucro", profit)

    if cur is None:
        row = TenantSalesSettings(
            tenant_id=user.tenant_id,
            commission_sale_percent=sale,
            commission_profit_percent=profit,
            goal_monthly_revenue=grev,
            goal_monthly_profit=gprof,
            updated_at=_utcnow(),
        )
        session.add(row)
        await session.flush()
        return row

    cur.commission_sale_percent = sale
    cur.commission_profit_percent = profit
    cur.goal_monthly_revenue = grev
    cur.goal_monthly_profit = gprof
    cur.updated_at = _utcnow()
    await session.flush()
    return cur
