from typing import Any
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from bee_autoprofit.domain.capabilities import effective_capabilities
from bee_autoprofit.domain.user_role import UserRole
from bee_autoprofit.infrastructure.models.user import User


class UserOut(BaseModel):
    id: UUID
    tenant_id: UUID
    email: str
    role: str
    vehicle_scope: str
    permission_overrides: dict[str, Any] | None
    is_active: bool
    capabilities: list[str] = Field(default_factory=list)

    model_config = {"from_attributes": True}


def user_to_out(user: User) -> "UserOut":
    """Serializa utilizador com capacidades efectivas (checklist C3)."""
    return UserOut(
        id=user.id,
        tenant_id=user.tenant_id,
        email=user.email,
        role=user.role,
        vehicle_scope=user.vehicle_scope,
        permission_overrides=user.permission_overrides,
        is_active=user.is_active,
        capabilities=sorted(effective_capabilities(user)),
    )


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole
    vehicle_scope: str | None = None
    permission_overrides: dict[str, bool] | None = None


class UserUpdate(BaseModel):
    role: UserRole | None = None
    vehicle_scope: str | None = None
    permission_overrides: dict[str, bool] | None = None
    is_active: bool | None = None
