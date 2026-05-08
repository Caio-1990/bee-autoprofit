import secrets
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.api.deps import get_db, require_superadmin_user
from bee_autoprofit.api.schemas.superadmin import (
    CreateRegistrationInviteRequest,
    CreateRegistrationInviteResponse,
)
from bee_autoprofit.application import auth_service
from bee_autoprofit.config import get_settings
from bee_autoprofit.infrastructure.models.user import User

router = APIRouter(prefix="/superadmin", tags=["superadmin"])


async def verify_superadmin_secret(
    x_bee_superadmin_secret: Annotated[str | None, Header()] = None,
) -> Literal[True]:
    s = get_settings()
    if not s.superadmin_secret:
        return True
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
    _actor: Annotated[User, Depends(require_superadmin_user)],
    _verified: Annotated[Literal[True], Depends(verify_superadmin_secret)],
    body: CreateRegistrationInviteRequest,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> CreateRegistrationInviteResponse:
    """Emite convite para criar loja + admin (enviar link ao cliente após contrato)."""
    try:
        raw, expires = await auth_service.create_registration_invite(
            session,
            tenant_name=body.tenant_name,
            tenant_cnpj=body.tenant_cnpj,
            email=str(body.email),
            enable_crm_integration=body.enable_crm_integration,
            expires_in_days=body.expires_in_days,
            note=body.note,
        )
    except ValueError as e:
        msg = str(e)
        if msg in {"Já existe uma loja com este CNPJ.", "Este e-mail já está registado."}:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=msg) from e
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg) from e
    return CreateRegistrationInviteResponse(
        invite_token=raw,
        expires_at=expires,
        tenant_name=body.tenant_name.strip(),
        tenant_cnpj=body.tenant_cnpj,
        email=str(body.email).strip().lower(),
        enable_crm_integration=body.enable_crm_integration,
    )
