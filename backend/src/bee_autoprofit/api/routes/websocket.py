"""Endpoints WebSocket para notificações em tempo real."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from bee_autoprofit.api.deps import get_current_user_ws
from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.websocket.manager import ws_manager

router = APIRouter()
logger = logging.getLogger(__name__)


@router.websocket("/ws/import-status")
async def import_status_websocket(
    websocket: WebSocket,
    user: Annotated[User, Depends(get_current_user_ws)],
) -> None:
    """WebSocket para receber notificações de status de importação."""
    await ws_manager.connect(websocket, user.tenant_id)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        logger.info("WebSocket desconectado: tenant=%s", user.tenant_id)
    finally:
        ws_manager.disconnect(websocket, user.tenant_id)
