from collections.abc import AsyncGenerator
from typing import Annotated
from uuid import UUID

import httpx
import jwt
from fastapi import Depends, HTTPException, Query, Request, WebSocket, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.domain.capabilities import Capability, has_capability
from bee_autoprofit.domain.ports.crm import CrmPort
from bee_autoprofit.domain.ports.whatsapp import WhatsAppPort
from bee_autoprofit.infrastructure.db import get_session_factory
from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.infrastructure.security import (
    TOKEN_USE_2FA_PENDING,
    decode_access_token,
)

_bearer = HTTPBearer(auto_error=False)


def get_brasilapi_client(request: Request) -> httpx.AsyncClient:
    """Cliente HTTP partilhado para a BrasilAPI (ciclo de vida da aplicação)."""
    return request.app.state.brasilapi_client


def get_crm_port(request: Request) -> CrmPort:
    """Port CRM injectado no arranque (por defeito `NoopCrmPort`)."""
    return request.app.state.crm_port


def get_whatsapp_port(request: Request) -> WhatsAppPort:
    """Port WhatsApp injectado no arranque (por defeito `NoopWhatsAppPort`)."""
    return request.app.state.whatsapp_port


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciais em falta",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = decode_access_token(credentials.credentials)
        if payload.get("token_use") == TOKEN_USE_2FA_PENDING:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Complete a verificação em dois passos (2FA) para obter um token de sessão.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        uid = UUID(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )

    result = await session.execute(select(User).where(User.id == uid))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Utilizador inválido")

    return user


def require_capability(capability: str):
    """Dependência: utilizador autenticado com a capacidade indicada."""

    async def _inner(
        current: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if not has_capability(current, capability):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Sem permissão para esta operação",
            )
        return current

    return _inner


def require_capabilities(*capabilities: str):
    """Todas as capacidades listadas são necessárias."""

    async def _inner(
        current: Annotated[User, Depends(get_current_user)],
    ) -> User:
        for cap in capabilities:
            if not has_capability(current, cap):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Sem permissão para esta operação",
                )
        return current

    return _inner


def require_capability_any(*capabilities: str):
    """Pelo menos uma das capacidades listadas."""

    async def _inner(
        current: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if not any(has_capability(current, c) for c in capabilities):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Sem permissão para esta operação",
            )
        return current

    return _inner


async def require_superadmin_user(
    current: Annotated[User, Depends(get_current_user)],
) -> User:
    if not has_capability(current, Capability.SUPERADMIN_MANAGE.value):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sem permissão de superadmin.",
        )
    return current


async def get_db_with_tenant(
    session: Annotated[AsyncSession, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> AsyncGenerator[AsyncSession, None]:
    """Sessão com `app.current_tenant_id` (RLS em tabelas tenant-scoped)."""
    await session.execute(
        text("SELECT set_config('app.current_tenant_id', :tid, true)"),
        {"tid": str(current.tenant_id)},
    )
    yield session


async def get_current_user_ws(
    websocket: WebSocket,
    session: Annotated[AsyncSession, Depends(get_db)],
    token: Annotated[str, Query()],
) -> User:
    """Autentica usuário via query param para conexão WebSocket."""
    try:
        payload = decode_access_token(token)
        if payload.get("token_use") == TOKEN_USE_2FA_PENDING:
            raise ValueError("Token em fluxo de 2FA")
        uid = UUID(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido ou expirado")

    result = await session.execute(select(User).where(User.id == uid))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Utilizador inválido")
    return user
