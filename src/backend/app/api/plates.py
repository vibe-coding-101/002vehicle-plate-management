from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.responses import success_response
from app.db.session import get_db
from app.dependencies.auth import require_password_changed
from app.schemas.plates import PlatePayload
from app.services import plates_service

router = APIRouter(prefix="/plates", tags=["plates"], dependencies=[Depends(require_password_changed)])


@router.get("/search")
def search_plates(
    q: str | None = None,
    limit: int = Query(default=10),
    db: Session = Depends(get_db),
):
    return success_response(plates_service.search_plates(db, q, limit))


@router.get("")
def list_plates(
    page: int = 1,
    pageSize: int = 20,
    keyword: str | None = None,
    vehicleType: str | None = None,
    db: Session = Depends(get_db),
):
    return success_response(plates_service.list_plates(db, page, pageSize, keyword, vehicleType))


@router.get("/{plate_id}")
def get_plate_detail(plate_id: int, db: Session = Depends(get_db)):
    return success_response(plates_service.get_plate_detail(db, plate_id))


@router.post("", status_code=201)
def create_plate(payload: PlatePayload, db: Session = Depends(get_db)):
    return success_response(plates_service.create_plate(db, payload.model_dump()), message="车牌登记成功", code=201)


@router.put("/{plate_id}")
def update_plate(plate_id: int, payload: PlatePayload, db: Session = Depends(get_db)):
    return success_response(plates_service.update_plate(db, plate_id, payload.model_dump()), message="车牌信息更新成功")


@router.delete("/{plate_id}")
def delete_plate(plate_id: int, db: Session = Depends(get_db)):
    plates_service.delete_plate(db, plate_id)
    return success_response(None, message="车牌删除成功")
