"""Ports (interfaces) para integrações externas — Épico M."""

from bee_autoprofit.domain.ports.crm import CrmLeadPayload, CrmPort
from bee_autoprofit.domain.ports.whatsapp import OutboundWhatsAppMessage, WhatsAppPort

__all__ = [
    "CrmLeadPayload",
    "CrmPort",
    "OutboundWhatsAppMessage",
    "WhatsAppPort",
]
