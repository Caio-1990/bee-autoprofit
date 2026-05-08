"""Importação de veículos a partir do XML Revendamais (Épico T)."""

from __future__ import annotations

import re
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.application import vehicle_service
from bee_autoprofit.domain.revendamais_xml import parse_revendamais_xml_bytes
from bee_autoprofit.domain.vehicle_state import VehicleState
from bee_autoprofit.infrastructure.models.import_log import ImportLog
from bee_autoprofit.infrastructure.models.tenant_revendamais_settings import (
    TenantRevendamaisSettings,
)
from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.infrastructure.models.vehicle import Vehicle

IMPORT_TYPE_REVENDAMAIS = "revendamais"
IMPORT_RUNNING = "running"
IMPORT_COMPLETED = "completed"
IMPORT_FAILED = "failed"
TRIGGER_SCHEDULED = "scheduled"
TRIGGER_MANUAL = "manual"
IMPORT_SOURCE = "revendamais"
PROGRESS_EVENT_EVERY = 25
ImportProgressCallback = Callable[[dict[str, object]], Awaitable[None]]


def _utcnow() -> datetime:
    return datetime.now(UTC)


def validate_revendamais_url(url: str) -> str:
    u = url.strip()
    low = u.lower()
    if not (
        low.startswith("http://app.revendamais.com.br/")
        or low.startswith("https://app.revendamais.com.br/")
    ):
        raise ValueError("URL deve ser do domínio app.revendamais.com.br")
    if not low.endswith(".xml"):
        raise ValueError("URL deve terminar em .xml")
    return u


def normalize_fipe_import(raw: str | None) -> str | None:
    if not raw:
        return None
    s = str(raw).strip()
    if re.match(r"^\d{6}-\d$", s):
        return s
    digits = re.sub(r"\D", "", s)
    if len(digits) == 7:
        return f"{digits[:6]}-{digits[6]}"
    return None


def _compose_notes(observacoes: str | None, opcionais: str | None) -> str | None:
    parts: list[str] = []
    if observacoes:
        parts.append(observacoes)
    if opcionais:
        parts.append(f"Opcionais: {opcionais}")
    return "\n\n".join(parts) if parts else None


async def fetch_xml(url: str) -> bytes:
    validate_revendamais_url(url)
    async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as client:
        r = await client.get(url)
        r.raise_for_status()
        return r.content


async def get_or_create_settings(
    session: AsyncSession, *, tenant_id: UUID
) -> TenantRevendamaisSettings:
    row = await session.get(TenantRevendamaisSettings, tenant_id)
    if row is None:
        row = TenantRevendamaisSettings(tenant_id=tenant_id, xml_url="", enabled=False)
        session.add(row)
        await session.flush()
    return row


async def has_running_import(session: AsyncSession, *, tenant_id: UUID) -> bool:
    n = (
        await session.execute(
            select(func.count())
            .select_from(ImportLog)
            .where(ImportLog.tenant_id == tenant_id, ImportLog.status == IMPORT_RUNNING),
        )
    ).scalar_one()
    return int(n) > 0


async def pick_import_actor(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    prefer_user_id: UUID | None,
) -> User:
    if prefer_user_id is not None:
        u = await session.get(User, prefer_user_id)
        if u is not None and u.tenant_id == tenant_id and u.is_active:
            return u
    r = await session.execute(
        select(User)
        .where(User.tenant_id == tenant_id, User.is_active.is_(True))
        .order_by(User.created_at.asc())
        .limit(1)
    )
    u = r.scalar_one_or_none()
    if u is None:
        raise ValueError("Não há utilizador activo nesta loja para registar a importação.")
    return u


async def create_running_log(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    triggered_by: str,
    user_id: UUID | None,
    xml_url: str,
) -> ImportLog:
    log = ImportLog(
        tenant_id=tenant_id,
        import_type=IMPORT_TYPE_REVENDAMAIS,
        triggered_by=triggered_by,
        triggered_by_user_id=user_id,
        started_at=_utcnow(),
        status=IMPORT_RUNNING,
        vehicles_processed=0,
        vehicles_created=0,
        vehicles_updated=0,
        vehicles_skipped=0,
        xml_url=xml_url,
    )
    session.add(log)
    await session.flush()
    return log


async def _vehicle_by_external_ref(
    session: AsyncSession, *, tenant_id: UUID, ref: str
) -> Vehicle | None:
    r = await session.execute(
        select(Vehicle).where(
            Vehicle.tenant_id == tenant_id,
            Vehicle.external_reference == ref,
        )
    )
    return r.scalar_one_or_none()


async def _vehicle_by_plate(
    session: AsyncSession, *, tenant_id: UUID, plate: str
) -> Vehicle | None:
    r = await session.execute(
        select(Vehicle).where(Vehicle.tenant_id == tenant_id, Vehicle.plate == plate)
    )
    return r.scalar_one_or_none()


async def execute_revendamais_import(
    session: AsyncSession,
    *,
    log_id: UUID,
    tenant_id: UUID,
    xml_url: str,
    triggered_by: str,
    triggered_by_user_id: UUID | None,
    progress_callback: ImportProgressCallback | None = None,
) -> None:
    log = await session.get(ImportLog, log_id)
    if log is None or log.tenant_id != tenant_id:
        return
    actor = await pick_import_actor(
        session, tenant_id=tenant_id, prefer_user_id=triggered_by_user_id
    )
    now = _utcnow()
    created = updated = skipped = 0
    raw = await fetch_xml(xml_url)
    items = parse_revendamais_xml_bytes(raw)
    log.vehicles_processed = len(items)

    async def publish_progress(processed: int) -> None:
        if progress_callback is None:
            return
        if processed != len(items) and processed % PROGRESS_EVENT_EVERY != 0:
            return
        await progress_callback(
            {
                "status": IMPORT_RUNNING,
                "vehicles_processed": processed,
                "vehicles_total": len(items),
                "vehicles_created": created,
                "vehicles_updated": updated,
                "vehicles_skipped": skipped,
            }
        )

    await publish_progress(0)
    for processed, data in enumerate(items, start=1):
        ref = data["external_reference"]
        plate = (data.get("plate") or "").strip().upper() or None
        if plate:
            plate_owner = await _vehicle_by_plate(session, tenant_id=tenant_id, plate=plate)
            if plate_owner is not None and plate_owner.external_reference != ref:
                skipped += 1
                await publish_progress(processed)
                continue
        existing = await _vehicle_by_external_ref(session, tenant_id=tenant_id, ref=ref)
        fipe_c = normalize_fipe_import(data.get("fipe_codigo"))
        notes = _compose_notes(data.get("observacoes"), data.get("opcionais"))
        planned = data.get("planned_sale_price")
        ref_fipe = data.get("reference_fipe_price")

        if existing is not None:
            if existing.state in (
                VehicleState.vendido.value,
                VehicleState.cancelado.value,
            ):
                existing.last_import_sync = now
                updated += 1
                await publish_progress(processed)
                continue
            existing.brand = str(data.get("brand") or "").strip() or existing.brand
            existing.model = str(data.get("model") or "").strip() or existing.model
            if data.get("model_year") is not None:
                existing.model_year = data["model_year"]
            if plate:
                other = await _vehicle_by_plate(session, tenant_id=tenant_id, plate=plate)
                if other is None or other.id == existing.id:
                    existing.plate = plate
            existing.mileage_km = data.get("mileage_km")
            existing.color = data.get("color")
            existing.fuel_type = data.get("fuel_type")
            existing.transmission = data.get("transmission")
            if planned is not None:
                existing.planned_sale_price = planned
            if fipe_c:
                existing.fipe_codigo = fipe_c
            if ref_fipe is not None:
                existing.reference_fipe_price = ref_fipe
            if notes:
                existing.notes = notes
            existing.last_import_sync = now
            existing.imported_from = IMPORT_SOURCE
            existing.updated_at = now
            updated += 1
            await publish_progress(processed)
            continue

        if plate:
            po = await _vehicle_by_plate(session, tenant_id=tenant_id, plate=plate)
            if po is not None:
                skipped += 1
                await publish_progress(processed)
                continue

        v = Vehicle(
            tenant_id=tenant_id,
            brand=str(data.get("brand") or "").strip() or "—",
            model=str(data.get("model") or "").strip() or "—",
            model_year=data.get("model_year"),
            plate=plate,
            purchase_amount=None,
            planned_sale_price=planned,
            min_sale_margin_percent=Decimal("5.00"),
            state=VehicleState.rascunho.value,
            stock_start_at=None,
            assigned_user_id=None,
            notes=notes,
            fipe_codigo=fipe_c,
            reference_fipe_price=ref_fipe,
            fipe_reference_month=None,
            external_reference=ref,
            imported_from=IMPORT_SOURCE,
            last_import_sync=now,
            mileage_km=data.get("mileage_km"),
            color=data.get("color"),
            fuel_type=data.get("fuel_type"),
            transmission=data.get("transmission"),
            created_at=now,
            updated_at=now,
        )
        session.add(v)
        await session.flush()

        await vehicle_service.transition_vehicle(
            session,
            user=actor,
            vehicle=v,
            to_state=VehicleState.disponivel.value,
            reason=f"Importação Revendamais (código {ref})",
        )
        created += 1
        await publish_progress(processed)

    log.status = IMPORT_COMPLETED
    log.completed_at = _utcnow()
    log.vehicles_created = created
    log.vehicles_updated = updated
    log.vehicles_skipped = skipped
    st = await get_or_create_settings(session, tenant_id=tenant_id)
    st.last_sync_at = log.completed_at
    st.updated_at = log.completed_at


async def schedule_import_and_run_in_background(
    *,
    log_id: UUID,
    tenant_id: UUID,
    xml_url: str,
    triggered_by: str,
    user_id: UUID | None,
    progress_callback: ImportProgressCallback | None = None,
) -> None:
    """Executado numa nova sessão (BackgroundTasks / scheduler)."""
    from sqlalchemy import text

    from bee_autoprofit.infrastructure.db import get_session_factory

    factory = get_session_factory()
    async with factory() as session:
        await session.execute(
            text("SELECT set_config('app.current_tenant_id', :tid, true)"),
            {"tid": str(tenant_id)},
        )
        try:
            await execute_revendamais_import(
                session,
                log_id=log_id,
                tenant_id=tenant_id,
                xml_url=xml_url,
                triggered_by=triggered_by,
                triggered_by_user_id=user_id,
                progress_callback=progress_callback,
            )
            await session.commit()
        except Exception as e:
            await session.rollback()
            async with factory() as s2:
                await s2.execute(
                    text("SELECT set_config('app.current_tenant_id', :tid, true)"),
                    {"tid": str(tenant_id)},
                )
                log = await s2.get(ImportLog, log_id)
                if log is not None:
                    log.status = IMPORT_FAILED
                    log.completed_at = _utcnow()
                    log.error_message = str(e)[:8000]
                    await s2.commit()
            raise


async def run_scheduled_imports_all_tenants() -> None:
    from sqlalchemy import text

    from bee_autoprofit.infrastructure.db import get_session_factory

    factory = get_session_factory()
    async with factory() as session:
        r = await session.execute(
            select(TenantRevendamaisSettings).where(TenantRevendamaisSettings.enabled.is_(True))
        )
        configs = list(r.scalars().all())
    for cfg in configs:
        url = (cfg.xml_url or "").strip()
        if not url:
            continue
        tid = cfg.tenant_id
        async with factory() as s:
            await s.execute(
                text("SELECT set_config('app.current_tenant_id', :tid, true)"),
                {"tid": str(tid)},
            )
            if await has_running_import(s, tenant_id=tid):
                continue
            log = await create_running_log(
                s,
                tenant_id=tid,
                triggered_by=TRIGGER_SCHEDULED,
                user_id=None,
                xml_url=url,
            )
            lid = log.id
            await s.commit()
        try:
            await schedule_import_and_run_in_background(
                log_id=lid,
                tenant_id=tid,
                xml_url=url,
                triggered_by=TRIGGER_SCHEDULED,
                user_id=None,
            )
        except Exception:
            continue
