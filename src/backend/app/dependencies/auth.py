from __future__ import annotations

from fastapi import Depends, Header

from app.core.exceptions import APIError
from app.core.security import decode_token


def get_current_user(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise APIError(401, "未认证，请先登录")
    token = authorization.split(" ", 1)[1]
    return decode_token(token)


def require_password_changed(
    user: dict = Depends(get_current_user),
) -> dict:
    """已认证用户即可访问，不再强制改密拦截。"""
    return user


def require_admin(
    user: dict = Depends(require_password_changed),
) -> dict:
    """要求当前用户角色为 admin。"""
    if user.get("role") != "admin":
        raise APIError(403, "需要管理员权限")
    return user


def require_user(
    user: dict = Depends(require_password_changed),
) -> dict:
    """要求当前用户角色为 admin 或 user（即已认证用户）。"""
    if user.get("role") not in ("admin", "user"):
        raise APIError(403, "无访问权限")
    return user
