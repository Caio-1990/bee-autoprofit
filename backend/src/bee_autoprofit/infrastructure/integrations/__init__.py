"""Adapters de integrações (implementações concretas)."""

from bee_autoprofit.infrastructure.integrations.noop_adapters import NoopCrmPort, NoopWhatsAppPort

__all__ = ["NoopCrmPort", "NoopWhatsAppPort"]
