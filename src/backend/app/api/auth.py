from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.responses import success_response
from app.db.session import get_db
from app.dependencies.auth import get_current_user, require_password_changed
from app.schemas.auth import ChangePasswordPayload, LoginPayload
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
def login(payload: LoginPayload, db: Session = Depends(get_db)):
    return success_response(auth_service.login(db, payload.username, payload.password))


@router.get("/me")
def me(user: dict = Depends(require_password_changed), db: Session = Depends(get_db)):
    return success_response(auth_service.get_me(db, user["id"]))


@router.put("/password")
def change_password(
    payload: ChangePasswordPayload,
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    auth_service.change_password(
        db,
        user["id"],
        payload.currentPassword,
        payload.newPassword,
        payload.confirmPassword,
    )
    return success_response(None, message="密码修改成功")
