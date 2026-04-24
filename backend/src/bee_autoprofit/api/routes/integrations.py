from typing import Any

from fastapi import APIRouter, Request

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.get("/status")
async def integration_status(request: Request) -> dict[str, Any]:
    """Expõe qual adapter está injectado (no-op por defeito — Épico M)."""
    crm = request.app.state.crm_port
    whatsapp = request.app.state.whatsapp_port
    return {
        "crm_adapter": type(crm).__name__,
        "whatsapp_adapter": type(whatsapp).__name__,
    }
