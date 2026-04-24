import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from bee_autoprofit.api.router import api_router
from bee_autoprofit.config import FipeProvider, database_target_for_log, get_settings
from bee_autoprofit.infrastructure.integrations.noop_adapters import NoopCrmPort, NoopWhatsAppPort

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    if settings.fipe_provider == FipeProvider.parallelum:
        base = settings.parallelum_fipe_base_url.rstrip("/") + "/"
    else:
        base = settings.brasilapi_base_url.rstrip("/")
    headers: dict[str, str] = {"User-Agent": settings.http_user_agent}
    if settings.fipe_provider == FipeProvider.parallelum:
        tok = settings.fipe_parallelum_subscription_token
        if tok and str(tok).strip():
            headers["X-Subscription-Token"] = str(tok).strip()
    app.state.brasilapi_client = httpx.AsyncClient(
        base_url=base,
        timeout=settings.brasilapi_timeout_seconds,
        headers=headers,
    )
    if settings.database_url:
        logger.info(
            "PostgreSQL (async): alvo=%s driver=%s timeout_s=%s",
            database_target_for_log(settings.database_url),
            settings.database_async_driver.value,
            settings.database_connect_timeout_seconds,
        )
    yield
    client: httpx.AsyncClient | None = getattr(app.state, "brasilapi_client", None)
    if client is not None:
        await client.aclose()
    from bee_autoprofit.infrastructure.db import dispose_engine

    try:
        await dispose_engine()
    except RuntimeError:
        pass


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, lifespan=lifespan)
    # Épico M: ports disponíveis antes do lifespan (útil em testes ASGI sem startup completo).
    app.state.crm_port = NoopCrmPort()
    app.state.whatsapp_port = NoopWhatsAppPort()

    @app.exception_handler(OperationalError)
    async def _db_operational_error(request: Request, exc: OperationalError) -> JSONResponse:
        orig = getattr(exc, "orig", None)
        raw_detail = str(orig) if orig is not None else str(exc)
        s = get_settings()
        target = (
            database_target_for_log(s.database_url)
            if s.database_url
            else "(sem DATABASE_URL montada; ver db_* no .env)"
        )
        logger.warning(
            "Erro operacional PostgreSQL → 503: %s %s — %s | alvo=%s",
            request.method,
            request.url.path,
            raw_detail[:500],
            target,
        )
        base = (
            "Não foi possível ligar ao PostgreSQL. Confirme que o serviço está acessível e que "
            "DB_HOST e DB_PORT (ou DATABASE_URL) coincidem com o destino real. "
            "Com túnel SSH (-L), use 127.0.0.1 e a porta local do túnel, não a porta só do servidor "
            "remoto. Diagnóstico: GET /api/v1/ready. "
            "Se o túnel caiu, reabra a sessão SSH e aguarde uns segundos; reinicie o uvicorn se mudou o .env."
        )
        if s.debug or s.app_env in ("development", "dev", "local"):
            safe = raw_detail.replace(s.db_password, "***") if s.db_password and raw_detail else raw_detail
            if len(safe) > 450:
                safe = safe[:450] + "…"
            base = f"{base} [dev] Técnico: {safe} | Alvo (só host/porta/bd): {target}"
        return JSONResponse(
            status_code=503,
            content={"detail": base},
        )
    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    if origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    app.include_router(api_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
