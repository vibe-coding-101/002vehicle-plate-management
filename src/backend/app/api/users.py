from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.responses import success_response
from app.db.session import get_db
from app.dependencies.auth import require_admin
from app.schemas.users import (
    CreateUserPayload,
    ResetPasswordPayload,
    UpdateRolePayload,
    StatusPayload,
)


from app.services import users_service

router = APIRouter(
    prefix="/users", tags=["users"], dependencies=[Depends(require_admin)]
)


@router.post("", status_code=201)
def create_user(payload: CreateUserPayload, db: Session = Depends(get_db)):
    result = users_service.create_user(
        db, payload.username, payload.password, payload.role.value
    )
    return success_response(result, message="用户创建成功", code=201)


@router.get("")
def list_users(db: Session = Depends(get_db)):
    return success_response(users_service.list_users(db))


@router.put("/{user_id}/role")
def update_role(
    user_id: int,
    payload: UpdateRolePayload,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    result = users_service.update_role(db, user_id, payload.role.value, current_user)
    return success_response(result, message="角色修改成功")


@router.put("/{user_id}/password")
def reset_password(
    user_id: int,
    payload: ResetPasswordPayload,
    db: Session = Depends(get_db),
):
    users_service.reset_password(db, user_id, payload.newPassword)
    return success_response(None, message="密码重置成功")


@router.put("/{user_id}/status")
def toggle_status(
    user_id: int,
    payload: StatusPayload,
    db: Session = Depends(get_db),
):
    users_service.toggle_status(db, user_id, payload.status)
    return success_response(None, message="状态修改成功")
