from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dates import ensure_aware, month_bounds, utcnow
from app.models import Plate, Record
from app.services.settings_service import get_settings_map


def parking_overview(db: Session) -> dict:
    settings = get_settings_map(db)
    total_spots = int(settings.get("total_spots", 100))
    in_count = db.execute(select(func.count()).select_from(Record).where(Record.status == "in")).scalar_one()
    monthly_in = db.execute(
        select(func.count()).select_from(Record).where(Record.status == "in", Record.vehicle_type == "monthly")
    ).scalar_one()
    temporary_in = db.execute(
        select(func.count()).select_from(Record).where(Record.status == "in", Record.vehicle_type != "monthly")
    ).scalar_one()

    available_spots = max(total_spots - in_count, 0)
    occupancy_rate = round(in_count / total_spots, 4) if total_spots > 0 else 0
    return {
        "totalSpots": total_spots,
        "occupiedSpots": in_count,
        "availableSpots": available_spots,
        "occupancyRate": occupancy_rate,
        "monthlyIn": monthly_in,
        "temporaryIn": temporary_in,
        "lastUpdated": utcnow().isoformat(timespec="milliseconds").replace("+00:00", "Z"),
    }


def peak_hours(db: Session, days: int | None) -> dict:
    safe_days = int(days or 7)
    if safe_days not in {7, 30}:
        safe_days = 7

    cutoff = utcnow() - timedelta(days=safe_days)
    rows = db.execute(select(Record).where(Record.entry_time >= cutoff)).scalars().all()
    hour_map = {hour: 0 for hour in range(24)}
    day_set = set()
    for row in rows:
        entry_time_aware = ensure_aware(row.entry_time)
        hour_map[entry_time_aware.astimezone(UTC).hour] += 1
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
            Plate.vehicle_type == "monthly",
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
            Record.status == "out",
            Record.vehicle_type.in_(("temporary", "unregistered")),
            Record.exit_time >= month_start_at,
            Record.exit_time < next_month_at,
        )
    ).scalar_one()
    return float(total or 0)


def revenue(db: Session) -> dict:
    settings = get_settings_map(db)
    monthly_rate = settings.get("monthly_rate", 200)
    today = utcnow().date()
    current_month_start, current_month_end, next_month = month_bounds(today)
    current_month_temp = _temporary_income_for_month(db, current_month_start, next_month)
    current_month_monthly = _monthly_income_for_month(db, current_month_start, current_month_end, monthly_rate)

    monthly_trend = []
    current_month_anchor = today.replace(day=1)
    for offset in range(-5, 1):
        month_start = _shift_months(current_month_anchor, offset)
        month_start, month_end, next_month_start = month_bounds(month_start)
        temporary_income = _temporary_income_for_month(db, month_start, next_month_start)
        monthly_income = _monthly_income_for_month(db, month_start, month_end, monthly_rate)
        monthly_trend.append(
            {
                "month": month_start.strftime("%Y-%m"),
                "temporaryIncome": temporary_income,
                "monthlyIncome": monthly_income,
            }
        )

    return {
        "currentMonth": {
            "month": current_month_start.strftime("%Y-%m"),
            "temporaryIncome": current_month_temp,
            "monthlyIncome": current_month_monthly,
            "totalIncome": current_month_temp + current_month_monthly,
        },
        "monthlyTrend": monthly_trend,
    }
