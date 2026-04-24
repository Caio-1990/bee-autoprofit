from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.api.deps import get_db, require_capability
from bee_autoprofit.api.schemas.user_invites import TenantUserInviteCreate, TenantUserInviteCreatedOut
from bee_autoprofit.api.schemas.users import UserCreate, UserOut, UserUpdate, user_to_out
from bee_autoprofit.application import tenant_user_invite_service, user_service
from bee_autoprofit.domain.capabilities import Capability
from bee_autoprofit.domain.user_role import UserRole
from bee_autoprofit.infrastructure.models.user import User

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserOut])
async def list_users(
    session: Annotated[AsyncSession, Depends(get_db)],
    current: Annotated[User, Depends(require_capability(Capability.USERS_READ.value))],
) -> list[UserOut]:
    rows = await user_service.list_users(session, tenant_id=current.tenant_id)
    return [user_to_out(u) for u in rows]


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def create_user_route(
    body: UserCreate,
    session: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[User, Depends(require_capability(Capability.USERS_MANAGE.value))],
) -> UserOut:
    if body.role == UserRole.admin and actor.role != UserRole.admin.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Apenas administradores podem criar outros administradores.",
        )
    try:
        u = await user_service.create_user(
            session,
            tenant_id=actor.tenant_id,
            email=str(body.email),
            password=body.password,
            role=body.role,
            vehicle_scope=body.vehicle_scope,
            permission_overrides=body.permission_overrides,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from e
    return user_to_out(u)


@router.patch("/{user_id}", response_model=UserOut)
async def update_user_route(
    user_id: UUID,
    body: UserUpdate,
    session: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[User, Depends(require_capability(Capability.USERS_MANAGE.value))],
) -> UserOut:
    target = await user_service.get_user_in_tenant(
        session, tenant_id=actor.tenant_id, user_id=user_id
    )
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilizador não encontrado.")

    if body.role == UserRole.admin and actor.role != UserRole.admin.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Apenas administradores podem atribuir o perfil administrador.",
        )

    patch = body.model_dump(exclude_unset=True)
    updated = await user_service.update_user_from_patch(session, user=target, patch=patch)
    return user_to_out(updated)


@router.post("/invites", response_model=TenantUserInviteCreatedOut, status_code=status.HTTP_201_CREATED)
async def create_tenant_user_invite_route(
    body: TenantUserInviteCreate,
    session: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[User, Depends(require_capability(Capability.USERS_MANAGE.value))],
) -> TenantUserInviteCreatedOut:
    """Convida e-mail para criar conta nesta loja (perfil e overrides pré-definidos)."""
    try:
        r = await tenant_user_invite_service.create_tenant_user_invite(
            session,
            actor=actor,
            email=str(body.email),
            role=body.role,
            vehicle_scope=body.vehicle_scope,
            permission_overrides=body.permission_overrides,
            expires_in_days=body.expires_in_days,
            note=body.note,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    return TenantUserInviteCreatedOut(
        email=r.email,
        expires_at=r.expires_at,
        invite_url=r.invite_url,
    )
