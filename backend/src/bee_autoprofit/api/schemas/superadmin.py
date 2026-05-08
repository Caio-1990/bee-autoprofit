from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from bee_autoprofit.domain.cnpj import normalize_and_validate_cnpj


class CreateRegistrationInviteRequest(BaseModel):
    tenant_name: str = Field(..., min_length=1, max_length=255)
    tenant_cnpj: str = Field(..., min_length=14, max_length=18)
    email: EmailStr
    enable_crm_integration: bool = False
    expires_in_days: int = Field(default=14, ge=1, le=90)
    note: str | None = Field(default=None, max_length=500)

    @field_validator("tenant_name")
    @classmethod
    def strip_tenant_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Nome da loja é obrigatório.")
        return cleaned

    @field_validator("tenant_cnpj", mode="before")
    @classmethod
    def validate_tenant_cnpj(cls, value: object) -> str:
        if value is None:
            raise ValueError("CNPJ da loja é obrigatório.")
        return normalize_and_validate_cnpj(str(value))


class CreateRegistrationInviteResponse(BaseModel):
    invite_token: str
    expires_at: datetime
    tenant_name: str
    tenant_cnpj: str
    email: str
    enable_crm_integration: bool = False
    register_path: str = "/register?invite="
