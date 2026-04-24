"""Categorias configuráveis de custo direto no veículo (Épico F)."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.infrastructure.models.vehicle_cost_category import VehicleCostCategory

_SLUG_RE = re.compile(r"^[a-z0-9_]{1,64}$")

_DEFAULT_CMVS: tuple[tuple[str, str, int], ...] = (
    ("compra", "Compra / aquisição", 10),
    ("pecas", "Peças e reparação", 20),
    ("documentacao", "Documentação e taxas", 30),
    ("transporte", "Transporte e logística", 40),
    ("outros", "Outros custos diretos", 90),
)


def _utcnow() -> datetime:
    return datetime.now(UTC)


def assert_valid_slug(slug: str) -> str:
    s = slug.strip().lower()
    if not _SLUG_RE.match(s):
        raise ValueError(
            "Slug inválido: use apenas minúsculas, números e underscore (1–64 caracteres).",
        )
    return s


async def ensure_default_vehicle_cost_categories(session: AsyncSession, *, tenant_id: UUID) -> None:
    """Garante categorias CMV padrão (idempotente).

    A migração inicial só inseriu para tenants que já existiam nessa data.
    """
    n = await session.scalar(
        select(func.count())
        .select_from(VehicleCostCategory)
        .where(VehicleCostCategory.tenant_id == tenant_id),
    )
    if int(n or 0) > 0:
        return
    now = _utcnow()
    async with session.begin_nested():
        for slug, name, sort_order in _DEFAULT_CMVS:
            session.add(
                VehicleCostCategory(
                    tenant_id=tenant_id,
                    slug=slug,
                    name=name,
                    sort_order=sort_order,
                    is_active=True,
                    created_at=now,
                )
            )
        try:
            await session.flush()
        except IntegrityError:
            # Outro pedido em paralelo ou migração já inseriu o mesmo slug.
            pass


async def list_categories(
    session: AsyncSession,
    *,
    user: User,
    include_inactive: bool = False,
) -> list[VehicleCostCategory]:
    await ensure_default_vehicle_cost_categories(session, tenant_id=user.tenant_id)
    q = select(VehicleCostCategory).where(VehicleCostCategory.tenant_id == user.tenant_id)
    if not include_inactive:
        q = q.where(VehicleCostCategory.is_active.is_(True))
    q = q.order_by(VehicleCostCategory.sort_order.asc(), VehicleCostCategory.slug.asc())
    result = await session.execute(q)
    return list(result.scalars().all())


async def get_active_category_for_tenant(
    session: AsyncSession, *, user: User, category_id: UUID
) -> VehicleCostCategory | None:
    row = await session.get(VehicleCostCategory, category_id)
    if row is None or row.tenant_id != user.tenant_id:
        return None
    if not row.is_active:
        return None
    return row


async def create_category(
    session: AsyncSession,
    *,
    user: User,
    slug: str,
    name: str,
    sort_order: int = 50,
) -> VehicleCostCategory:
    s = assert_valid_slug(slug)
    n = name.strip()
    if not n:
        raise ValueError("Nome da categoria é obrigatório.")
    dup = await session.execute(
        select(VehicleCostCategory.id).where(
            VehicleCostCategory.tenant_id == user.tenant_id,
            VehicleCostCategory.slug == s,
        )
    )
    if dup.scalar_one_or_none() is not None:
        raise ValueError("Já existe uma categoria com este slug nesta loja.")
    row = VehicleCostCategory(
        tenant_id=user.tenant_id,
        slug=s,
        name=n,
        sort_order=sort_order,
        is_active=True,
        created_at=_utcnow(),
    )
    session.add(row)
    await session.flush()
    return row


async def resolve_category_for_vehicle_cost(
    session: AsyncSession, *, user: User, category_id: UUID
) -> VehicleCostCategory:
    row = await get_active_category_for_tenant(session, user=user, category_id=category_id)
    if row is None:
        raise ValueError("Categoria de custo inválida ou inativa.")
    return row
