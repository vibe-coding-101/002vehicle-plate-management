from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class UserRole(str, Enum):
    admin = "admin"
    user = "user"


class CreateUserPayload(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=6)
    role: UserRole = UserRole.user


class UpdateRolePayload(BaseModel):
    role: UserRole


class ResetPasswordPayload(BaseModel):
    newPassword: str = Field(..., min_length=6)


class StatusPayload(BaseModel):
    status: str = Field(..., pattern=r"^(active|inactive)$")
