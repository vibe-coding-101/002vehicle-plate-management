from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import APIError
from app.core.security import password_to_hash
from app.models import User

_USER_ACTIVE = User.deleted_at.is_(None)


def create_user(db: Session, username: str, password: str, role: str) -> dict:
    if len(username) < 2 or len(username) > 64:
        raise APIError(400, "用户名长度需在2-64位之间")
    if len(password) < 6:
        raise APIError(400, "密码不少于6位")

    existing = db.execute(
        select(User.id).where(_USER_ACTIVE, User.username == username)
    ).first()
    if existing:
        raise APIError(409, "用户名已存在")

    user = User(
        username=username,
        password_hash=password_to_hash(password),
        role=role,
        force_change_password=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _format_user(user)


def list_users(db: Session) -> list[dict]:
    rows = db.execute(
        select(User).where(_USER_ACTIVE).order_by(User.created_at.desc())
    ).scalars()
    return [_format_user(row) for row in rows]


def update_role(
    db: Session, target_user_id: int, new_role: str, current_user: dict
) -> dict:
    if target_user_id == current_user["id"]:
        raise APIError(400, "不允许修改自己的角色")

    user = db.get(User, target_user_id)
    if user is None or user.deleted_at is not None:
        raise APIError(404, "用户不存在")

    old_role = user.role
    user.role = new_role
    db.flush()

    # 确保系统中至少保留一个 admin
    if old_role == "admin" and new_role != "admin":
        admin_count = db.execute(
            select(func.count())
            .select_from(User)
            .where(_USER_ACTIVE, User.role == "admin")
        ).scalar_one()
        if admin_count < 1:
            db.rollback()
            raise APIError(400, "系统必须保留至少一个管理员")

    db.commit()
    db.refresh(user)
    return _format_user(user)


def reset_password(db: Session, target_user_id: int, new_password: str) -> None:
    if len(new_password) < 6:
        raise APIError(400, "密码不少于6位")

    user = db.get(User, target_user_id)
    if user is None:
        raise APIError(404, "用户不存在")

    user.password_hash = password_to_hash(new_password)
    user.force_change_password = True
    db.commit()


def toggle_status(db: Session, user_id: int, status: str) -> None:
    user = db.get(User, user_id)
    if user is None or user.deleted_at is not None:
        raise APIError(404, "用户不存在")
    user.status = status
    db.commit()


def _format_user(user: User) -> dict:
    from app.core.dates import format_datetime

    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "forceChangePassword": user.force_change_password,
        "status": user.status,
        "createdAt": format_datetime(user.created_at),
        "updatedAt": format_datetime(user.updated_at),
    }
