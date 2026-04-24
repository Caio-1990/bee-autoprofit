"""Épico M1 — ports CRM/WhatsApp e adapters no-op."""

import uuid

import pytest
from httpx import ASGITransport, AsyncClient

from bee_autoprofit.domain.ports.crm import CrmLeadPayload
from bee_autoprofit.domain.ports.whatsapp import OutboundWhatsAppMessage
from bee_autoprofit.infrastructure.integrations.noop_adapters import NoopCrmPort, NoopWhatsAppPort
from bee_autoprofit.main import create_app


@pytest.mark.asyncio
async def test_integrations_status_endpoint() -> None:
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/v1/integrations/status")
    assert r.status_code == 200
    body = r.json()
    assert body["crm_adapter"] == "NoopCrmPort"
    assert body["whatsapp_adapter"] == "NoopWhatsAppPort"


@pytest.mark.asyncio
async def test_noop_crm_port_methods() -> None:
    crm = NoopCrmPort()
    tid = uuid.uuid4()
    await crm.upsert_contact(
        CrmLeadPayload(
            tenant_id=tid,
            email="lead@exemplo.com",
            display_name="Lead Teste",
            source="unit-test",
            metadata={"k": "v"},
        )
    )
    await crm.sync_pipeline_stage(
        tenant_id=tid,
        external_deal_id="deal-1",
        stage="qualified",
    )


@pytest.mark.asyncio
async def test_noop_whatsapp_send_returns_none() -> None:
    wa = NoopWhatsAppPort()
    mid = await wa.send_text(
        OutboundWhatsAppMessage(
            to_e164="+5511999990000",
            body="Olá",
            idempotency_key="test-1",
        )
    )
    assert mid is None
