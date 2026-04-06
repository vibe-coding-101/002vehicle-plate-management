from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.responses import success_response
from app.db.session import get_db
from app.dependencies.auth import require_admin
from app.schemas.settings import UpdateSettingsPayload
from app.services import settings_service

router = APIRouter(prefix="/settings", tags=["settings"], dependencies=[Depends(require_admin)])


@router.get("")
def get_settings(db: Session = Depends(get_db)):
    return success_response(settings_service.get_settings_values(db))


@router.put("")
def update_settings(payload: UpdateSettingsPayload, db: Session = Depends(get_db)):
    # 过滤掉 None 值，只传有值的字段
    data = {k: v for k, v in payload.model_dump().items() if v is not None}
    if not data:
        from app.core.exceptions import APIError
        raise APIError(400, "请至少提供一个设置项")
    return success_response(settings_service.update_settings(db, data), message="设置已保存")
