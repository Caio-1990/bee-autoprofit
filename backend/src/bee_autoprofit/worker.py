"""
Worker ARQ para importação Revendamais em processo separado.
"""

import json
import logging
from typing import Any
from uuid import UUID

from arq.connections import RedisSettings

from bee_autoprofit.application import crm_import_service
from bee_autoprofit.config import get_settings

# 1. Forçar exibição de logs no Docker
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

IMPORT_EVENTS_CHANNEL = "import_events"


async def _publish_ws_event(redis: Any, tenant_id: str, log_id: str, status: str, extra_data: dict = None):
    """Envia o evento no formato exato que o WebSocketManager do FastAPI espera."""
    if extra_data is None:
        extra_data = {}
        
    payload = {
        "type": "import_status_update",
        "tenant_id": str(tenant_id),
        "data": {
            "importLogId": str(log_id),
            "status": status,
            **extra_data
        }
    }
    
    message = json.dumps(payload)
    try:
        await redis.publish(IMPORT_EVENTS_CHANNEL, message)
        logger.info(f"[ARQ] Pub/Sub: Publicado status '{status}' para log {log_id}")
    except Exception as e:
        logger.error(f"[ARQ] Pub/Sub: Falha ao publicar status '{status}': {e}")


async def arq_revendamais_import(
    ctx: dict[str, Any],
    log_id: str,
    tenant_id: str,
    xml_url: str,
    triggered_by: str,
    triggered_by_user_id: str | None,
) -> dict[str, Any]:
    """Processa a importação e notifica via Redis Pub/Sub."""
    
    redis = ctx["redis"]
    logger.info(f"[ARQ] Iniciando job para log_id={log_id} tenant_id={tenant_id}")

    # 2. Callback para atualizar progresso em tempo real no frontend
    async def publish_progress(event_data: dict[str, object]) -> None:
        status = str(event_data.pop("status", "running"))
        await _publish_ws_event(redis, tenant_id, log_id, status, event_data)

    try:
        uid = UUID(str(triggered_by_user_id)) if triggered_by_user_id else None
        lid = UUID(str(log_id))
        tid = UUID(str(tenant_id))
        
        # 3. Chama a função que já cuida da sessão e do RLS perfeitamente
        await crm_import_service.schedule_import_and_run_in_background(
            log_id=lid,
            tenant_id=tid,
            xml_url=xml_url,
            triggered_by=triggered_by,
            user_id=uid,
            progress_callback=publish_progress,
        )

        # 4. Sucesso: Publica evento final "completed"
        await _publish_ws_event(redis, tenant_id, log_id, "completed")
        return {"status": "ok", "import_log_id": log_id}

    except Exception as e:
        logger.exception(f"[ARQ] Erro na importação log_id={log_id}: {e}")
        # 5. Falha: Publica evento final "failed" com o erro para o frontend
        await _publish_ws_event(redis, tenant_id, log_id, "failed", {"error_message": str(e)[:500]})
        return {"status": "error", "detail": str(e)[:500]}


class WorkerSettings:
    """Configuração do worker ARQ."""
    _s = get_settings()
    
    redis_settings = RedisSettings(
        host=_s.redis_host,
        port=_s.redis_port,
        database=_s.redis_db,
    )
    
    functions = [arq_revendamais_import]
    max_jobs = 10
    job_timeout = 600  # Tempo limite de 10 min
    log_results = True