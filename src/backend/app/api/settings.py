from __future__ import annotations

from fastapi import APIRouter, Body, Depends
from sqlalchemy.orm import Session

from app.core.responses import success_response
from app.db.session import get_db
from app.dependencies.auth import require_password_changed
from app.services import settings_service

router = APIRouter(prefix="/settings", tags=["settings"], dependencies=[Depends(require_password_changed)])


@router.get("")
def get_settings(db: Session = Depends(get_db)):
    return success_response(settings_service.get_settings_values(db))


@router.put("")
def update_settings(payload: dict = Body(...), db: Session = Depends(get_db)):
    return success_response(settings_service.update_settings(db, payload), message="设置已保存")
