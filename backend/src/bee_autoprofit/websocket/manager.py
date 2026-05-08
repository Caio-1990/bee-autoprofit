"""Gerenciador de conexões WebSocket para notificações em tempo real."""

from __future__ import annotations

import asyncio
import json
import logging
from uuid import UUID

import redis.asyncio as aioredis
from fastapi import WebSocket

# Configuração de log para aparecer no Docker
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ConnectionManager:
    """Gerencia conexões WebSocket por tenant."""

    def __init__(self) -> None:
        self.active_connections: dict[UUID, set[WebSocket]] = {}
        self.redis: aioredis.Redis | None = None
        self._listener_task: asyncio.Task[None] | None = None

    async def connect(self, websocket: WebSocket, tenant_id: UUID) -> None:
        await websocket.accept()
        self.active_connections.setdefault(tenant_id, set()).add(websocket)
        logger.info(f"WebSocket conectado para tenant {tenant_id}")

    def disconnect(self, websocket: WebSocket, tenant_id: UUID) -> None:
        if tenant_id in self.active_connections:
            self.active_connections[tenant_id].discard(websocket)
            if not self.active_connections[tenant_id]:
                del self.active_connections[tenant_id]
        logger.info(f"WebSocket desconectado para tenant {tenant_id}")

    async def broadcast_to_tenant(self, tenant_id: UUID, message: dict[str, object | None]) -> None:
        """Envia uma mensagem para todos os clientes conectados de um tenant específico."""
        if tenant_id not in self.active_connections:
            return

        dead_connections: set[WebSocket] = set()
        for connection in self.active_connections[tenant_id]:
            try:
                await connection.send_json(message)
            except Exception as exc:
                logger.warning(f"Erro ao enviar mensagem WebSocket para tenant {tenant_id}: {exc}")
                dead_connections.add(connection)

        for conn in dead_connections:
            self.disconnect(conn, tenant_id)

    async def listen_redis_events(self, redis_host: str, redis_port: int, redis_db: int) -> None:
        """Escuta eventos no Redis Pub/Sub e repassa para os WebSockets corretos."""
        pubsub = None
        url = f"redis://{redis_host}:{redis_port}/{redis_db}"
        
        try:
            self.redis = aioredis.from_url(url)
            pubsub = self.redis.pubsub()
            await pubsub.subscribe("import_events")
            logger.info("WebSocket manager: Escutando canal 'import_events' no Redis")

            async for message in pubsub.listen():
                if message.get("type") != "message":
                    continue
                
                try:
                    # O dado bruto vem como string JSON do Redis
                    data_raw = message.get("data")
                    if not data_raw:
                        continue
                        
                    event = json.loads(data_raw)
                    
                    # Extrai o tenant_id da raiz para saber para qual grupo enviar
                    tenant_id_str = event.get("tenant_id")
                    if not tenant_id_str:
                        logger.warning(f"Evento recebido sem tenant_id: {event}")
                        continue
                    
                    tenant_id = UUID(tenant_id_str)
                    
                    # Logamos o repasse
                    logger.info(f"Repassando evento {event.get('type')} para tenant {tenant_id}")
                    
                    # Repassa o evento INTEIRO para o frontend (incluindo as chaves type e data)
                    await self.broadcast_to_tenant(tenant_id, event)
                    
                except Exception as exc:
                    logger.error(f"Erro ao processar mensagem do Redis Pub/Sub: {exc}")

        except asyncio.CancelledError:
            logger.info("Listener Redis de WebSocket cancelado")
            raise
        except Exception as exc:
            logger.error(f"Erro crítico no listener Redis: {exc}")
        finally:
            if pubsub is not None:
                await pubsub.close()
            if self.redis is not None:
                await self.redis.aclose()
                self.redis = None

    async def start_listener(self, redis_host: str, redis_port: int, redis_db: int) -> None:
        """Inicia a task de escuta do Redis se ela não estiver rodando."""
        if self._listener_task is None or self._listener_task.done():
            self._listener_task = asyncio.create_task(
                self.listen_redis_events(redis_host, redis_port, redis_db)
            )

    async def shutdown(self) -> None:
        """Encerra a task e as conexões do Redis."""
        if self._listener_task is not None and not self._listener_task.done():
            self._listener_task.cancel()
            try:
                await self._listener_task
            except asyncio.CancelledError:
                pass
        self._listener_task = None
        if self.redis is not None:
            await self.redis.aclose()
            self.redis = None


ws_manager = ConnectionManager()