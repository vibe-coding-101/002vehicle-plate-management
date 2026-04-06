from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.responses import success_response
from app.db.session import get_db
from app.dependencies.auth import require_password_changed
from app.schemas.records import RecordCreatePayload, RecordExitPayload, RecordPlateExitPayload
from app.services import records_service

router = APIRouter(prefix="/records", tags=["records"], dependencies=[Depends(require_password_changed)])


@router.get("/export")
def export_records(
    plateNumber: str | None = None,
    vehicleType: str | None = None,
    status: str | None = None,
    entryStartDate: str | None = None,
    entryEndDate: str | None = None,
    exitStartDate: str | None = None,
    exitEndDate: str | None = None,
    tzOffset: int = 0,
    db: Session = Depends(get_db),
):
    csv_content, filename = records_service.export_records(
        db,
        plateNumber,
        vehicleType,
        status,
        entryStartDate,
        entryEndDate,
        exitStartDate,
        exitEndDate,
        tzOffset,
    )
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return Response(content=csv_content, media_type="text/csv; charset=utf-8", headers=headers)


@router.get("/check-in")
def check_in_status(plateNumber: str | None = None, db: Session = Depends(get_db)):
    return success_response(records_service.check_in_status(db, plateNumber))


@router.get("")
def list_records(
    page: int = 1,
    pageSize: int = 20,
    plateNumber: str | None = None,
    vehicleType: str | None = None,
    status: str | None = None,
    entryStartDate: str | None = None,
    entryEndDate: str | None = None,
    exitStartDate: str | None = None,
    exitEndDate: str | None = None,
    sortBy: str = "entry_time",
    sortOrder: str = "desc",
    db: Session = Depends(get_db),
):
    return success_response(
        records_service.list_records(
            db,
            page,
            pageSize,
            plateNumber,
            vehicleType,
            status,
            entryStartDate,
            entryEndDate,
            exitStartDate,
            exitEndDate,
            sortBy,
            sortOrder,
        )
    )


@router.post("", status_code=201)
def create_record(payload: RecordCreatePayload, db: Session = Depends(get_db)):
    return success_response(
        records_service.create_record(db, payload.plateNumber, payload.entryTime),
        message="进场登记成功",
        code=201,
    )


@router.post("/exit")
def exit_record_by_plate(payload: RecordPlateExitPayload, db: Session = Depends(get_db)):
    return success_response(
        records_service.exit_record_by_plate(db, payload.plateNumber, payload.exitTime),
        message="出场登记成功",
    )


@router.put("/{record_id}/exit")
def exit_record(record_id: int, payload: RecordExitPayload, db: Session = Depends(get_db)):
    return success_response(records_service.exit_record(db, record_id, payload.exitTime), message="出场登记成功")
