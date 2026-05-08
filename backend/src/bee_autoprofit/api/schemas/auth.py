from typing import Any
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator

from bee_autoprofit.domain.cnpj import normalize_and_validate_cnpj


class RegisterTenantRequest(BaseModel):
    """Primeiro registo: cria loja + utilizador admin."""

    tenant_name: str = Field(..., min_length=1, max_length=255)
    cnpj: str = Field(..., min_length=14, max_length=18)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    invite_token: str | None = Field(
        default=None,
        max_length=512,
        description="Obrigatório quando REGISTRATION_REQUIRES_INVITE=true (link ?invite=).",
    )
    enable_crm_integration: bool = False

    @field_validator("tenant_name")
    @classmethod
    def strip_tenant_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Nome da loja é obrigatório.")
        return cleaned

    @field_validator("cnpj", mode="before")
    @classmethod
    def validate_cnpj(cls, value: object) -> str:
        if value is None:
            raise ValueError("CNPJ é obrigatório.")
        return normalize_and_validate_cnpj(str(value))


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class LoginResponse(BaseModel):
    """Se `requires_2fa`, `access_token` é um JWT curto para POST /auth/login/2fa."""

    access_token: str
    token_type: str = "bearer"
    requires_2fa: bool = False
    # Quando `requires_2fa` é True, o cliente só conhece o estado após POST /auth/login/2fa.
    force_2fa_setup: bool = False


class TwoFaLoginRequest(BaseModel):
    pending_token: str = Field(..., min_length=20)
    code: str = Field(..., min_length=6, max_length=32)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    force_2fa_setup: bool = False


class UserResponse(BaseModel):
    id: UUID
    tenant_id: UUID
    email: str
    role: str
    vehicle_scope: str = "all"
    permission_overrides: dict[str, Any] | None = None
    is_active: bool
    totp_enabled: bool = False
    force_2fa_setup: bool = False
    capabilities: list[str] = Field(default_factory=list)
    tenant_crm_integration_enabled: bool = False

    model_config = {"from_attributes": True}


class TotpSetupStartResponse(BaseModel):
    secret_base32: str
    otpauth_uri: str


class TotpConfirmSetupRequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=16)


class TotpConfirmSetupResponse(BaseModel):
    backup_codes: list[str]


class TotpDisableRequest(BaseModel):
    password: str = Field(..., min_length=1, max_length=128)
    code: str = Field(..., min_length=6, max_length=32)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ForgotPasswordResponse(BaseModel):
    message: str


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=8, max_length=128)
