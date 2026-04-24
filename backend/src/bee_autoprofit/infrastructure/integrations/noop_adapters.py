"""Implementações no-op dos ports M1 (substituíveis por adapters reais)."""

from __future__ import annotations

import logging
from uuid import UUID

from bee_autoprofit.domain.ports.crm import CrmLeadPayload
from bee_autoprofit.domain.ports.whatsapp import OutboundWhatsAppMessage

logger = logging.getLogger(__name__)


class NoopCrmPort:
    """CRM stub: regista em log (nível debug) e não chama rede."""

    async def upsert_contact(self, payload: CrmLeadPayload) -> None:
        logger.debug(
            "NoopCrmPort.upsert_contact tenant=%s email=%s source=%s",
            payload.tenant_id,
            payload.email,
            payload.source,
        )

    async def sync_pipeline_stage(
        self,
        *,
        tenant_id: UUID,
        external_deal_id: str,
        stage: str,
    ) -> None:
        logger.debug(
            "NoopCrmPort.sync_pipeline_stage tenant=%s deal=%s stage=%s",
            tenant_id,
            external_deal_id,
            stage,
        )


class NoopWhatsAppPort:
    """WhatsApp stub: não envia mensagens."""

    async def send_text(self, message: OutboundWhatsAppMessage) -> str | None:
        logger.debug(
            "NoopWhatsAppPort.send_text to=%s len(body)=%s",
            message.to_e164,
            len(message.body),
        )
        return None
