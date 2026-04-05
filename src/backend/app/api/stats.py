from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.responses import success_response
from app.db.session import get_db
from app.dependencies.auth import require_password_changed
from app.services import stats_service

router = APIRouter(prefix="/stats", tags=["stats"], dependencies=[Depends(require_password_changed)])


@router.get("/parking-overview")
def parking_overview(db: Session = Depends(get_db)):
    return success_response(stats_service.parking_overview(db))


@router.get("/peak-hours")
def peak_hours(days: int = 7, db: Session = Depends(get_db)):
    return success_response(stats_service.peak_hours(db, days))


@router.get("/revenue")
def revenue(db: Session = Depends(get_db)):
    return success_response(stats_service.revenue(db))
