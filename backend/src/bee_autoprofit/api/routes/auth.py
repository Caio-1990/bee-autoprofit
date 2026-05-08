from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.api.deps import get_current_user, get_db
from bee_autoprofit.api.schemas.auth import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    LoginResponse,
    RegisterTenantRequest,
    ResetPasswordRequest,
    TokenResponse,
    TotpConfirmSetupRequest,
    TotpConfirmSetupResponse,
    TotpDisableRequest,
    TotpSetupStartResponse,
    TwoFaLoginRequest,
    UserResponse,
)
from bee_autoprofit.api.schemas.user_invites import (
    AcceptTenantInviteRequest,
    TenantInvitePreviewOut,
)
from bee_autoprofit.application import auth_service, tenant_user_invite_service
from bee_autoprofit.config import get_settings
from bee_autoprofit.domain.capabilities import effective_capabilities
from bee_autoprofit.infrastructure.models.tenant import Tenant
from bee_autoprofit.infrastructure.models.user import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/registration-status")
async def registration_status() -> dict[str, bool]:
    """Indica se o registo público exige convite (para a SPA ajustar o fluxo)."""
    return {"requires_invite": get_settings().registration_requires_invite}


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register_tenant(
    body: RegisterTenantRequest,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    try:
        token, _user = await auth_service.register_tenant_and_admin(
            session,
            tenant_name=body.tenant_name,
            cnpj=body.cnpj,
            email=str(body.email),
            password=body.password,
            invite_token=body.invite_token,
            enable_crm_integration=body.enable_crm_integration,
        )
    except ValueError as e:
        msg = str(e)
        if msg in {"Este e-mail já está registado.", "Este CNPJ já está registado."}:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=msg) from e
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg) from e
    return TokenResponse(access_token=token, force_2fa_setup=_user.force_2fa_setup)


@router.post("/login", response_model=LoginResponse)
async def login(
    body: LoginRequest,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> LoginResponse:
    try:
        outcome = await auth_service.login(
            session,
            email=str(body.email),
            password=body.password,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e)) from e
    return LoginResponse(
        access_token=outcome.access_token,
        requires_2fa=outcome.requires_2fa,
        force_2fa_setup=(
            outcome.user.force_2fa_setup
            if not outcome.requires_2fa
            else False
        ),
    )


@router.post("/login/2fa", response_model=TokenResponse)
async def login_two_factor(
    body: TwoFaLoginRequest,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    try:
        token, _user = await auth_service.complete_totp_login(
            session,
            pending_token=body.pending_token,
            code=body.code,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e)) from e
    return TokenResponse(access_token=token, force_2fa_setup=_user.force_2fa_setup)


@router.get("/me", response_model=UserResponse)
async def me(
    current: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> UserResponse:
    caps = sorted(effective_capabilities(current))
    tenant = await session.get(Tenant, current.tenant_id)
    return UserResponse(
        id=current.id,
        tenant_id=current.tenant_id,
        email=current.email,
        role=current.role,
        vehicle_scope=current.vehicle_scope,
        permission_overrides=current.permission_overrides,
        is_active=current.is_active,
        totp_enabled=current.totp_enabled,
        force_2fa_setup=current.force_2fa_setup,
        capabilities=caps,
        tenant_crm_integration_enabled=bool(tenant.crm_integration_enabled) if tenant else False,
    )


@router.post("/me/totp/setup/start", response_model=TotpSetupStartResponse)
async def totp_setup_start(
    current: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TotpSetupStartResponse:
    try:
        secret, uri = await auth_service.totp_setup_start(session, current)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    return TotpSetupStartResponse(secret_base32=secret, otpauth_uri=uri)


@router.post("/me/totp/setup/confirm", response_model=TotpConfirmSetupResponse)
async def totp_setup_confirm(
    body: TotpConfirmSetupRequest,
    current: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TotpConfirmSetupResponse:
    try:
        codes = await auth_service.totp_setup_confirm(session, current, code=body.code)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    return TotpConfirmSetupResponse(backup_codes=codes)


@router.post("/me/totp/disable", status_code=status.HTTP_204_NO_CONTENT)
async def totp_disable(
    body: TotpDisableRequest,
    current: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    try:
        await auth_service.totp_disable(
            session,
            current,
            password=body.password,
            code=body.code,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.get("/tenant-invite/preview", response_model=TenantInvitePreviewOut)
async def tenant_invite_preview(
    session: Annotated[AsyncSession, Depends(get_db)],
    token: Annotated[str, Query(min_length=10, max_length=512)],
) -> TenantInvitePreviewOut:
    try:
        p = await tenant_user_invite_service.preview_tenant_user_invite(session, raw_token=token)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    return TenantInvitePreviewOut(
        email_masked=p.email_masked,
        tenant_name=p.tenant_name,
        role=p.role,
        expires_at=p.expires_at,
    )


@router.post(
    "/accept-tenant-invite",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
async def accept_tenant_invite(
    body: AcceptTenantInviteRequest,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    try:
        token, _user = await tenant_user_invite_service.accept_tenant_user_invite(
            session,
            raw_token=body.token,
            password=body.password,
        )
    except ValueError as e:
        msg = str(e)
        if "já está registado" in msg:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=msg) from e
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg) from e
    return TokenResponse(access_token=token, force_2fa_setup=_user.force_2fa_setup)


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
async def forgot_password(
    body: ForgotPasswordRequest,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ForgotPasswordResponse:
    await auth_service.request_password_reset(session, email=str(body.email))
    return ForgotPasswordResponse(
        message="Se existir uma conta com este e-mail, receberá instruções para redefinir a senha."
    )


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
async def reset_password(
    body: ResetPasswordRequest,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    try:
        await auth_service.reset_password(session, token=body.token, new_password=body.new_password)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
