from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class CreateRegistrationInviteRequest(BaseModel):
    email: EmailStr
    expires_in_days: int = Field(default=14, ge=1, le=90)
    note: str | None = Field(default=None, max_length=500)


class CreateRegistrationInviteResponse(BaseModel):
    invite_token: str
    expires_at: datetime
    email: str
    register_path: str = "/register?invite="
