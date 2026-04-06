from __future__ import annotations

from urllib.parse import quote

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dates import day_range, ensure_aware, format_datetime, format_datetime_local, parse_date, parse_datetime, utcnow
from app.core.exceptions import APIError
from app.models import Plate, Record

_RECORD_ACTIVE = Record.deleted_at.is_(None)
_PLATE_ACTIVE = Plate.deleted_at.is_(None)
from app.services.settings_service import get_settings_map
from app.utils.fee import calculate_fee
from app.utils.validators import validate_plate_number


def format_record(record: Record) -> dict:
    return {
        "id": record.id,
        "plateId": record.plate_id,
        "plateNumber": record.plate_number,
        "vehicleType": record.vehicle_type,
        "entryTime": format_datetime(record.entry_time),
        "exitTime": format_datetime(record.exit_time),
        "durationMinutes": record.duration_minutes,
        "fee": record.fee,
        "status": record.status,
        "createdAt": format_datetime(record.created_at),
        "updatedAt": format_datetime(record.updated_at),
    }


def _build_record_filters(
    plate_number: str | None = None,
    vehicle_type: str | None = None,
    status: str | None = None,
    entry_start_date: str | None = None,
    entry_end_date: str | None = None,
    exit_start_date: str | None = None,
    exit_end_date: str | None = None,
) -> list:
    filters = [_RECORD_ACTIVE]
    if plate_number and plate_number.strip():
        filters.append(Record.plate_number.like(f"%{plate_number.strip()}%"))
    if vehicle_type in {"monthly", "temporary", "unregistered"}:
        filters.append(Record.vehicle_type == vehicle_type)
    if status in {"in", "out"}:
        filters.append(Record.status == status)

    entry_start, entry_end = day_range(entry_start_date, entry_end_date)
    if entry_start:
        filters.append(Record.entry_time >= entry_start)
    if entry_end:
        filters.append(Record.entry_time <= entry_end)

    exit_start, exit_end = day_range(exit_start_date, exit_end_date)
    if exit_start:
        filters.append(Record.exit_time >= exit_start)
    if exit_end:
        filters.append(Record.exit_time <= exit_end)

    return filters


def export_records(
    db: Session,
    plate_number: str | None = None,
    vehicle_type: str | None = None,
    status: str | None = None,
    entry_start_date: str | None = None,
    entry_end_date: str | None = None,
    exit_start_date: str | None = None,
    exit_end_date: str | None = None,
    tz_offset: int = 0,
) -> tuple[str, str]:
    start = entry_start_date or exit_start_date
    end = entry_end_date or exit_end_date
    if start and end:
        diff_days = (parse_date(end) - parse_date(start)).days
        if diff_days > 365:
            raise APIError(400, "导出日期范围不能超过365天")

    rows = db.execute(
        select(Record)
        .where(*_build_record_filters(plate_number, vehicle_type, status, entry_start_date, entry_end_date, exit_start_date, exit_end_date))
        .order_by(Record.entry_time.desc())
    ).scalars()

    vehicle_type_map = {"monthly": "月租", "temporary": "临时", "unregistered": "未登记", "registered": "临时"}
    status_map = {"in": "在场", "out": "已离场"}

    csv_lines = ["\ufeff序号,车牌号,车辆类型,进场时间,出场时间,停留时长(分钟),应收金额(元),状态"]
    for index, row in enumerate(rows, start=1):
        csv_lines.append(
            ",".join(
                [
                    str(index),
                    row.plate_number,
                    vehicle_type_map.get(row.vehicle_type, row.vehicle_type),
                    format_datetime_local(row.entry_time, tz_offset),
                    format_datetime_local(row.exit_time, tz_offset),
                    "" if row.duration_minutes is None else str(row.duration_minutes),
                    str(row.fee if row.fee is not None else 0),
                    status_map.get(row.status, row.status),
                ]
            )
        )

    start_str = start_date.replace("-", "") if start_date else "all"
    end_str = end_date.replace("-", "") if end_date else "all"
    filename = quote(f"进出记录_{start_str}_{end_str}.csv")
    return "\n".join(csv_lines), filename


def check_in_status(db: Session, plate_number: str | None) -> dict:
    if not plate_number or not plate_number.strip():
        raise APIError(400, "车牌号不能为空")

    active_record = db.execute(
        select(Record)
        .where(Record.plate_number == plate_number.strip().upper(), Record.status == "in")
        .order_by(Record.entry_time.desc())
        .limit(1)
    ).scalar_one_or_none()

    return {
        "hasActiveRecord": active_record is not None,
        "record": (
            {
                "id": active_record.id,
                "plateNumber": active_record.plate_number,
                "vehicleType": active_record.vehicle_type,
                "entryTime": format_datetime(active_record.entry_time),
            }
            if active_record
            else None
        ),
    }


def list_records(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    plate_number: str | None = None,
    vehicle_type: str | None = None,
    status: str | None = None,
    entry_start_date: str | None = None,
    entry_end_date: str | None = None,
    exit_start_date: str | None = None,
    exit_end_date: str | None = None,
    sort_by: str = "entry_time",
    sort_order: str = "desc",
) -> dict:
    safe_page = max(int(page or 1), 1)
    safe_page_size = int(page_size or 20)
    if safe_page_size not in {10, 20, 50}:
        safe_page_size = 20
    offset = (safe_page - 1) * safe_page_size

    sort_map = {
        "entry_time": Record.entry_time,
        "exit_time": Record.exit_time,
        "fee": Record.fee,
        "created_at": Record.created_at,
    }
    order_column = sort_map.get(sort_by, Record.entry_time)
    if str(sort_order).lower() == "asc":
        order_by = order_column.asc()
    else:
        order_by = order_column.desc()

    filters = _build_record_filters(plate_number, vehicle_type, status, entry_start_date, entry_end_date, exit_start_date, exit_end_date)
    total = db.execute(select(func.count()).select_from(Record).where(*filters)).scalar_one()
    rows = db.execute(
        select(Record)
        .where(*filters)
        .order_by(order_by)
        .offset(offset)
        .limit(safe_page_size)
    ).scalars()

    return {
        "list": [format_record(row) for row in rows],
        "total": total,
        "page": safe_page,
        "pageSize": safe_page_size,
    }


def create_record(db: Session, plate_number: str | None, entry_time: str | None) -> dict:
    try:
        trimmed_plate = validate_plate_number(plate_number or "")
    except ValueError as e:
        raise APIError(400, str(e))

    settings = get_settings_map(db)
    total_spots = int(settings.get("total_spots", 100))
    in_count = db.execute(select(func.count()).select_from(Record).where(_RECORD_ACTIVE, Record.status == "in")).scalar_one()
    if in_count >= total_spots:
        raise APIError(400, f"车位已满（{in_count}/{total_spots}），无法进场")

    active_record = db.execute(
        select(Record)
        .where(Record.plate_number == trimmed_plate, Record.status == "in")
        .limit(1)
    ).scalar_one_or_none()
    if active_record:
        raise APIError(
            409,
            "该车牌存在未出场记录",
            data={
                "existingRecord": {
                    "id": active_record.id,
                    "plateNumber": active_record.plate_number,
                    "entryTime": format_datetime(active_record.entry_time),
                }
            },
        )

    plate = db.execute(select(Plate).where(_PLATE_ACTIVE, Plate.plate_number == trimmed_plate)).scalar_one_or_none()
    now = parse_datetime(entry_time) if entry_time else utcnow()

    if plate and plate.monthly_start and plate.monthly_end:
        vehicle_type = "monthly"
    elif plate:
        vehicle_type = "temporary"
    else:
        vehicle_type = "unregistered"

    record = Record(
        plate_id=plate.id if plate else None,
        plate_number=trimmed_plate,
        vehicle_type=vehicle_type,
        entry_time=now,
        status="in",
        fee=0,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    data = format_record(record)
    data["registered"] = plate is not None
    return data


def _apply_exit_to_record(db: Session, record: Record, exit_time: str | None) -> dict:
    if record.status == "out":
        raise APIError(400, "该记录已出场")

    exit_time_value = parse_datetime(exit_time) if exit_time else utcnow()
    entry_time_aware = ensure_aware(record.entry_time)
    if exit_time_value < entry_time_aware:
        raise APIError(400, "出场时间不能早于进场时间")

    duration_minutes = round((exit_time_value - entry_time_aware).total_seconds() / 60)
    fee_data = calculate_fee(duration_minutes, record.vehicle_type, get_settings_map(db))

    record.exit_time = exit_time_value
    record.duration_minutes = duration_minutes
    record.fee = fee_data["fee"]
    record.status = "out"
    db.commit()
    db.refresh(record)

    data = format_record(record)
    data["feeDetail"] = fee_data["feeDetail"]
    return data


def exit_record(db: Session, record_id: int, exit_time: str | None) -> dict:
    record = db.get(Record, record_id)
    if record is None:
        raise APIError(404, "记录不存在")
    return _apply_exit_to_record(db, record, exit_time)


def exit_record_by_plate(db: Session, plate_number: str | None, exit_time: str | None) -> dict:
    try:
        trimmed_plate = validate_plate_number(plate_number or "")
    except ValueError as e:
        raise APIError(400, str(e))
    record = db.execute(
        select(Record)
        .where(Record.plate_number == trimmed_plate, Record.status == "in")
        .order_by(Record.entry_time.desc())
        .limit(1)
    ).scalar_one_or_none()

    if record is None:
        raise APIError(404, "该车牌当前无在场记录")

    return _apply_exit_to_record(db, record, exit_time)
