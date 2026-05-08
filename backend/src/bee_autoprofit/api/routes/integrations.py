import logging
from typing import Annotated, Any
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.api.deps import get_db_with_tenant, require_capability
from bee_autoprofit.api.schemas.integrations import (
    ImportLogOut,
    ImportStartedOut,
    RevendamaisConfigOut,
    RevendamaisConfigUpdate,
    RevendamaisImportBody,
    RevendamaisTestXmlBody,
    RevendamaisTestXmlOut,
)
from bee_autoprofit.application import crm_import_service
from bee_autoprofit.domain.capabilities import Capability
from bee_autoprofit.domain.revendamais_xml import parse_revendamais_xml_bytes
from bee_autoprofit.infrastructure.models.import_log import ImportLog
from bee_autoprofit.infrastructure.models.user import User

router = APIRouter(prefix="/integrations", tags=["integrations"])
logger = logging.getLogger(__name__)

_revendamais_admin = require_capability(Capability.INTEGRATIONS_MANAGE.value)


@router.get("/status")
async def integration_status(request: Request) -> dict[str, Any]:
    """Expõe qual adapter está injectado (no-op por defeito — Épico M)."""
    crm = request.app.state.crm_port
    whatsapp = request.app.state.whatsapp_port
    return {
        "crm_adapter": type(crm).__name__,
        "whatsapp_adapter": type(whatsapp).__name__,
    }


@router.get("/revendamais/config", response_model=RevendamaisConfigOut)
async def get_revendamais_config(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    user: Annotated[User, Depends(_revendamais_admin)],
) -> RevendamaisConfigOut:
    row = await crm_import_service.get_or_create_settings(
        session, tenant_id=user.tenant_id
    )
    return RevendamaisConfigOut(
        xml_url=row.xml_url or "",
        enabled=bool(row.enabled),
        last_sync_at=row.last_sync_at,
    )


@router.post("/revendamais/config", response_model=RevendamaisConfigOut)
async def update_revendamais_config(
    body: RevendamaisConfigUpdate,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    user: Annotated[User, Depends(_revendamais_admin)],
) -> RevendamaisConfigOut:
    row = await crm_import_service.get_or_create_settings(session, tenant_id=user.tenant_id)
    if body.xml_url is not None:
        u = body.xml_url.strip()
        if u:
            crm_import_service.validate_revendamais_url(u)
        row.xml_url = u
    if body.enabled is not None:
        row.enabled = body.enabled
    if body.test_fetch and (row.xml_url or "").strip():
        raw = await crm_import_service.fetch_xml(row.xml_url.strip())
        _ = parse_revendamais_xml_bytes(raw)
    return RevendamaisConfigOut(
        xml_url=row.xml_url or "",
        enabled=bool(row.enabled),
        last_sync_at=row.last_sync_at,
    )


@router.post("/revendamais/test-xml", response_model=RevendamaisTestXmlOut)
async def test_revendamais_xml(
    body: RevendamaisTestXmlBody,
    _: Annotated[User, Depends(_revendamais_admin)],
) -> RevendamaisTestXmlOut:
    crm_import_service.validate_revendamais_url(body.xml_url)
    raw = await crm_import_service.fetch_xml(body.xml_url.strip())
    items = parse_revendamais_xml_bytes(raw)
    return RevendamaisTestXmlOut(ok=True, vehicles_in_xml=len(items))


@router.post(
    "/revendamais/import",
    response_model=ImportStartedOut,
    status_code=status.HTTP_202_ACCEPTED,
)
async def start_revendamais_import(
    request: Request,
    body: RevendamaisImportBody,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    user: Annotated[User, Depends(_revendamais_admin)],
) -> ImportStartedOut:
    url = (body.xml_url or "").strip()
    if not url:
        row = await crm_import_service.get_or_create_settings(session, tenant_id=user.tenant_id)
        url = (row.xml_url or "").strip()
    if not url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Indique xml_url no pedido ou configure a URL nas integrações.",
        )
    crm_import_service.validate_revendamais_url(url)
    if await crm_import_service.has_running_import(session, tenant_id=user.tenant_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe uma importação em curso para esta loja.",
        )
    log = await crm_import_service.create_running_log(
        session,
        tenant_id=user.tenant_id,
        triggered_by=crm_import_service.TRIGGER_MANUAL,
        user_id=user.id,
        xml_url=url,
    )
    log_id = log.id
    tenant_id = user.tenant_id
    await session.commit()

    redis_pool = getattr(request.app.state, "redis_pool", None)
    if redis_pool is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Fila de importação indisponível (Redis/ARQ). "
                "Configure REDIS_HOST/REDIS_PORT e execute o worker: "
                "arq bee_autoprofit.worker.WorkerSettings"
            ),
        )

    logger.info("Enqueue ARQ import log_id=%s tenant_id=%s", log_id, tenant_id)
    job = await redis_pool.enqueue_job(
        "arq_revendamais_import",
        str(log_id),
        str(tenant_id),
        url,
        crm_import_service.TRIGGER_MANUAL,
        str(user.id),
    )
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Não foi possível enfileirar a importação.",
        )
    logger.info("ARQ job enqueued job_id=%s import_log_id=%s", job.job_id, log_id)
    return ImportStartedOut(import_log_id=log_id, status="queued", job_id=job.job_id)


@router.get("/import-logs", response_model=list[ImportLogOut])
async def list_import_logs(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    user: Annotated[User, Depends(_revendamais_admin)],
    limit: int = 50,
) -> list[ImportLog]:
    lim = min(max(limit, 1), 200)
    r = await session.execute(
        select(ImportLog)
        .where(ImportLog.tenant_id == user.tenant_id)
        .order_by(ImportLog.started_at.desc())
        .limit(lim)
    )
    return list(r.scalars().all())


@router.get("/import-logs/{log_id}", response_model=ImportLogOut)
async def get_import_log(
    log_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    user: Annotated[User, Depends(_revendamais_admin)],
) -> ImportLog:
    log = await session.get(ImportLog, log_id)
    if log is None or log.tenant_id != user.tenant_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Registo não encontrado.")
    return log


@router.get("/import-logs/{log_id}/status")
async def get_import_log_status(
    log_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    user: Annotated[User, Depends(_revendamais_admin)],
) -> dict[str, Any]:
    log = await session.get(ImportLog, log_id)
    if log is None or log.tenant_id != user.tenant_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Registo não encontrado.")
    return {
        "status": log.status,
        "vehicles_processed": log.vehicles_processed,
        "vehicles_created": log.vehicles_created,
        "vehicles_updated": log.vehicles_updated,
        "vehicles_skipped": log.vehicles_skipped,
        "error_message": log.error_message,
    }
