from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import APIError
from app.core.security import build_token, password_to_hash, verify_password
from app.middleware.login_limiter import check_login_limit, record_login_failure, record_login_success
from app.models import Admin


def login(db: Session, username: str | None, password: str | None) -> dict:
    if not username or not password:
        raise APIError(400, "用户名和密码不能为空")

    check_login_limit(username)
    admin = db.execute(select(Admin).where(Admin.username == username)).scalar_one_or_none()
    if admin is None or not verify_password(password, admin.password_hash):
        record_login_failure(username)
        raise APIError(401, "用户名或密码错误")

    record_login_success(username)
    token, expires_in = build_token({"id": admin.id, "username": admin.username})
    return {"token": token, "expiresIn": expires_in, "forceChangePassword": admin.force_change_pwd}


def get_me(db: Session, user_id: int) -> dict:
    admin = db.get(Admin, user_id)
    if admin is None:
        raise APIError(404, "用户不存在")
    return {"id": admin.id, "username": admin.username}


def change_password(
    db: Session,
    user_id: int,
    current_password: str | None,
    new_password: str | None,
    confirm_password: str | None,
) -> None:
    if not current_password or not new_password or not confirm_password:
        raise APIError(400, "请填写完整密码信息")
    if len(new_password) < 6:
        raise APIError(400, "新密码不少于6位")
    if new_password != confirm_password:
        raise APIError(400, "新密码与确认密码不一致")

    admin = db.get(Admin, user_id)
    if admin is None:
        raise APIError(404, "用户不存在")
    if not verify_password(current_password, admin.password_hash):
        raise APIError(401, "当前密码错误")

    admin.password_hash = password_to_hash(new_password)
    admin.force_change_pwd = False
    db.commit()
