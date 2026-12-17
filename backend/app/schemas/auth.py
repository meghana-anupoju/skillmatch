from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class GoogleLoginRequest(BaseModel):
    id_token: str = Field(min_length=10, max_length=5000)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str
    target_role: str | None
    college_year: int | None
    consent_at: datetime | None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ProfileUpdate(BaseModel):
    target_role: str | None = Field(default=None, max_length=100)
    college_year: int | None = Field(default=None, ge=1, le=6)
    consent: bool | None = None


class DevLoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=120, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    name: str = Field(default="Test Student", max_length=100)
