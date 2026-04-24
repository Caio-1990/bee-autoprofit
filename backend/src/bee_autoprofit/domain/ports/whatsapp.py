from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class OutboundWhatsAppMessage:
    """Mensagem de texto outbound (número em formato internacional, ex.: +5511999990000)."""

    to_e164: str
    body: str
    idempotency_key: str | None = None


class WhatsAppPort(Protocol):
    """Contrato para envio de mensagens WhatsApp (Twilio, Meta Cloud API, etc.)."""

    async def send_text(self, message: OutboundWhatsAppMessage) -> str | None:
        """
        Envia texto; devolve identificador do fornecedor quando existir.
        No-op devolve None.
        """
