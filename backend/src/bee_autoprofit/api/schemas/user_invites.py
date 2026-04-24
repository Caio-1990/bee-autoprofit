from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from bee_autoprofit.domain.user_role import UserRole


class TenantUserInviteCreate(BaseModel):
    email: EmailStr
    role: UserRole
    vehicle_scope: str | None = Field(
        default=None,
        description="all | assigned; por defeito conforme o perfil (vendedor → assigned).",
    )
    permission_overrides: dict[str, bool] | None = Field(
        default=None,
        description="Overrides JSON, ex.: {\"finance.write\": true} sobre o mapa do perfil.",
    )
    expires_in_days: int = Field(default=14, ge=1, le=90)
    note: str | None = Field(default=None, max_length=500)


class TenantUserInviteCreatedOut(BaseModel):
    email: str
    expires_at: datetime
    invite_url: str


class TenantInvitePreviewOut(BaseModel):
    email_masked: str
    tenant_name: str
    role: str
    expires_at: datetime


class AcceptTenantInviteRequest(BaseModel):
    token: str = Field(..., min_length=10, max_length=512)
    password: str = Field(..., min_length=8, max_length=128)
