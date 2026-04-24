from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True, slots=True)
class CrmLeadPayload:
    """Dados mínimos para sincronizar um contacto / lead com um CRM externo."""

    tenant_id: UUID
    email: str
    display_name: str | None
    source: str
    metadata: dict[str, str] | None = None


class CrmPort(Protocol):
    """Contrato para CRM (HubSpot, Pipedrive, RD Station, …).

    Implementação concreta num passo seguinte.
    """

    async def upsert_contact(self, payload: CrmLeadPayload) -> None:
        """Cria ou actualiza contacto no CRM."""

    async def sync_pipeline_stage(
        self,
        *,
        tenant_id: UUID,
        external_deal_id: str,
        stage: str,
    ) -> None:
        """Actualiza estágio de oportunidade / negócio."""
