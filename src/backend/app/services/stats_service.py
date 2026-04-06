from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dates import ensure_aware, month_bounds, utcnow
from app.models import Plate, Record
from app.services.settings_service import get_settings_map

_RECORD_ACTIVE = Record.deleted_at.is_(None)
_PLATE_ACTIVE = Plate.deleted_at.is_(None)


def parking_overview(db: Session) -> dict:
    settings = get_settings_map(db)
    total_spots = int(settings.get("total_spots", 100))
    plate_count = db.execute(select(func.count()).select_from(Plate).where(_PLATE_ACTIVE)).scalar_one()
    in_count = db.execute(select(func.count()).select_from(Record).where(_RECORD_ACTIVE, Record.status == "in")).scalar_one()
    monthly_in = db.execute(
        select(func.count()).select_from(Record).where(_RECORD_ACTIVE, Record.status == "in", Record.vehicle_type == "monthly")
    ).scalar_one()
    temporary_in = db.execute(
        select(func.count()).select_from(Record).where(_RECORD_ACTIVE, Record.status == "in", Record.vehicle_type != "monthly")
    ).scalar_one()

    available_spots = max(total_spots - in_count, 0)
    occupancy_rate = round(in_count / total_spots, 4) if total_spots > 0 else 0
    return {
        "totalSpots": total_spots,
        "plateCount": plate_count,
        "occupiedSpots": in_count,
        "availableSpots": available_spots,
        "occupancyRate": occupancy_rate,
        "monthlyIn": monthly_in,
        "temporaryIn": temporary_in,
        "lastUpdated": utcnow().isoformat(timespec="milliseconds").replace("+00:00", "Z"),
    }


def peak_hours(db: Session, days: int | None, tz_offset: int = 0) -> dict:
    safe_days = int(days or 7)
    if safe_days not in {7, 30}:
        safe_days = 7

    cutoff = utcnow() - timedelta(days=safe_days)
    rows = db.execute(select(Record).where(_RECORD_ACTIVE, Record.entry_time >= cutoff)).scalars().all()
    hour_map = {hour: 0 for hour in range(24)}
    day_set = set()
    for row in rows:
        entry_time_aware = ensure_aware(row.entry_time)
        local_hour = (entry_time_aware.astimezone(UTC).hour - tz_offset // 60) % 24
        hour_map[local_hour] += 1
        day_set.add(entry_time_aware.date())

    actual_days = max(len(day_set), 1)
    hours = [{"hour": hour, "avgCount": round(hour_map[hour] / actual_days, 1)} for hour in range(24)]
    top_peak_hours = sorted(hours, key=lambda item: item["avgCount"], reverse=True)[:3]
    return {"days": safe_days, "hours": hours, "topPeakHours": top_peak_hours}


def _shift_months(reference: date, delta: int) -> date:
    year = reference.year + ((reference.month - 1 + delta) // 12)
    month = (reference.month - 1 + delta) % 12 + 1
    return date(year, month, 1)


def _monthly_income_for_month(db: Session, month_start: date, month_end: date, monthly_rate: float) -> float:
    monthly_count = db.execute(
        select(func.count()).select_from(Plate).where(
            _PLATE_ACTIVE,
            Plate.monthly_start <= month_end,
            Plate.monthly_end >= month_start,
        )
    ).scalar_one()
    return monthly_count * monthly_rate


def _temporary_income_for_month(db: Session, month_start: date, next_month: date) -> float:
    month_start_at = datetime.combine(month_start, time.min, tzinfo=UTC)
    next_month_at = datetime.combine(next_month, time.min, tzinfo=UTC)
    total = db.execute(
        select(func.coalesce(func.sum(Record.fee), 0)).where(
            _RECORD_ACTIVE,
            Record.status == "out",
            Record.vehicle_type.in_(("temporary", "unregistered")),
            Record.exit_time >= month_start_at,
            Record.exit_time < next_month_at,
        )
    ).scalar_one()
    return float(total or 0)


def revenue(db: Session, start_month: str | None = None, end_month: str | None = None) -> dict:
    settings = get_settings_map(db)
    monthly_rate = float(settings.get("monthly_rate", 200))
    today = utcnow().date()

    # 解析自定义范围，默认最近6个月
    if start_month and end_month:
        try:
            anchor_start = datetime.strptime(start_month, "%Y-%m").date().replace(day=1)
        except ValueError:
            anchor_start = _shift_months(today.replace(day=1), -5)
        try:
            anchor_end = datetime.strptime(end_month, "%Y-%m").date().replace(day=1)
        except ValueError:
            anchor_end = today.replace(day=1)
    else:
        anchor_start = _shift_months(today.replace(day=1), -5)
        anchor_end = today.replace(day=1)

    if anchor_start > anchor_end:
        anchor_start, anchor_end = anchor_end, anchor_start

    month_count = (anchor_end.year - anchor_start.year) * 12 + (anchor_end.month - anchor_start.month) + 1
    month_count = max(1, min(month_count, 24))

    monthly_trend = []
    for i in range(month_count):
        m = _shift_months(anchor_start, i)
        m_start, m_end, m_next = month_bounds(m)
        temporary_income = _temporary_income_for_month(db, m_start, m_next)
        monthly_income = _monthly_income_for_month(db, m_start, m_end, monthly_rate)
        monthly_trend.append(
            {
                "month": m_start.strftime("%Y-%m"),
                "temporaryIncome": temporary_income,
                "monthlyIncome": monthly_income,
            }
        )

    # 当月汇总
    cur_start, cur_end, cur_next = month_bounds(today)
    cur_temp = _temporary_income_for_month(db, cur_start, cur_next)
    cur_monthly = _monthly_income_for_month(db, cur_start, cur_end, monthly_rate)

    return {
        "currentMonth": {
            "month": cur_start.strftime("%Y-%m"),
            "temporaryIncome": cur_temp,
            "monthlyIncome": cur_monthly,
            "totalIncome": cur_temp + cur_monthly,
        },
        "monthlyTrend": monthly_trend,
    }
