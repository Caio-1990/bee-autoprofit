import secrets
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.api.deps import get_db
from bee_autoprofit.api.schemas.superadmin import (
    CreateRegistrationInviteRequest,
    CreateRegistrationInviteResponse,
)
from bee_autoprofit.application import auth_service
from bee_autoprofit.config import get_settings

router = APIRouter(prefix="/superadmin", tags=["superadmin"])


async def verify_superadmin_secret(
    x_bee_superadmin_secret: Annotated[str | None, Header()] = None,
) -> Literal[True]:
    s = get_settings()
    if not s.superadmin_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SUPERADMIN_SECRET não configurado no servidor.",
        )
    if not x_bee_superadmin_secret or not secrets.compare_digest(
        x_bee_superadmin_secret,
        s.superadmin_secret,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Credenciais de superadmin inválidas.",
        )
    return True


@router.post(
    "/registration-invites",
    response_model=CreateRegistrationInviteResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_registration_invite(
    _verified: Annotated[Literal[True], Depends(verify_superadmin_secret)],
    body: CreateRegistrationInviteRequest,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> CreateRegistrationInviteResponse:
    """Emite convite para criar loja + admin (enviar link ao cliente após contrato)."""
    raw, expires = await auth_service.create_registration_invite(
        session,
        email=str(body.email),
        expires_in_days=body.expires_in_days,
        note=body.note,
    )
    return CreateRegistrationInviteResponse(
        invite_token=raw,
        expires_at=expires,
        email=str(body.email).strip().lower(),
    )
