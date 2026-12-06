
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field
from pydantic import ConfigDict


class UserRegister(BaseModel):
    """Validate new user registration data."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    """Validate user login credentials."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    """Return an authentication access token."""

    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    """Return safe public user information."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    is_verified: bool

