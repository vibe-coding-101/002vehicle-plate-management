from __future__ import annotations

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import APIError
from app.core.security import decode_token
from app.db.session import get_db
from app.models import Admin


def get_current_user(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise APIError(401, "未认证，请先登录")
    token = authorization.split(" ", 1)[1]
    return decode_token(token)


def require_password_changed(
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """强制改密拦截：如果用户需要强制改密，只允许访问改密接口，其他接口返回 403。"""
    admin = db.execute(select(Admin).where(Admin.id == user["id"])).scalar_one_or_none()
    if admin and admin.force_change_pwd:
        raise APIError(403, "请先修改初始密码")
    return user
