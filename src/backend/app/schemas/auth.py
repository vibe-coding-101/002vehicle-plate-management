from __future__ import annotations

from pydantic import BaseModel


class LoginPayload(BaseModel):
    username: str | None = None
    password: str | None = None


class ChangePasswordPayload(BaseModel):
    currentPassword: str | None = None
    newPassword: str | None = None
    confirmPassword: str | None = None
