from __future__ import annotations

import re

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.dates import format_date, format_datetime, parse_date
from app.core.exceptions import APIError
from app.models import Plate

PLATE_REGEX = re.compile(r"^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤川青藏琼宁][A-Z][A-Z0-9]{5,6}$")


def format_plate(plate: Plate) -> dict:
    return {
        "id": plate.id,
        "plateNumber": plate.plate_number,
        "ownerName": plate.owner_name,
        "phone": plate.phone,
        "vehicleType": plate.vehicle_type,
        "monthlyStart": format_date(plate.monthly_start),
        "monthlyEnd": format_date(plate.monthly_end),
        "remark": plate.remark,
        "createdAt": format_datetime(plate.created_at),
        "updatedAt": format_datetime(plate.updated_at),
    }


def search_plates(db: Session, q: str | None, limit: int = 10) -> list[dict]:
    if not q or not q.strip():
        raise APIError(400, "搜索关键词不能为空")
    safe_limit = min(max(int(limit or 10), 1), 20)
    rows = db.execute(
        select(Plate)
        .where(Plate.plate_number.like(f"{q.strip()}%"))
        .order_by(Plate.plate_number)
        .limit(safe_limit)
    ).scalars()
    return [
        {
            "id": row.id,
            "plateNumber": row.plate_number,
            "ownerName": row.owner_name,
            "vehicleType": row.vehicle_type,
        }
        for row in rows
    ]


def list_plates(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    keyword: str | None = None,
    vehicle_type: str | None = None,
) -> dict:
    safe_page = max(int(page or 1), 1)
    safe_page_size = int(page_size or 20)
    if safe_page_size not in {10, 20, 50}:
        safe_page_size = 20
    offset = (safe_page - 1) * safe_page_size

    filters = []
    if keyword and keyword.strip():
        pattern = f"%{keyword.strip()}%"
        filters.append(or_(Plate.plate_number.like(pattern), Plate.owner_name.like(pattern)))
    if vehicle_type in {"monthly", "temporary"}:
        filters.append(Plate.vehicle_type == vehicle_type)

    total = db.execute(select(func.count()).select_from(Plate).where(*filters)).scalar_one()
    rows = db.execute(
        select(Plate)
        .where(*filters)
        .order_by(Plate.created_at.desc())
        .offset(offset)
        .limit(safe_page_size)
    ).scalars()

    return {
        "list": [format_plate(row) for row in rows],
        "total": total,
        "page": safe_page,
        "pageSize": safe_page_size,
    }


def get_plate_detail(db: Session, plate_id: int) -> dict:
    plate = db.get(Plate, plate_id)
    if plate is None:
        raise APIError(404, "车牌记录不存在")
    return format_plate(plate)


def _validate_plate_payload(payload: dict) -> tuple[str, str, str, object | None, object | None, str | None, str | None]:
    plate_number = payload.get("plateNumber")
    owner_name = payload.get("ownerName")
    vehicle_type = payload.get("vehicleType")
    phone = payload.get("phone")
    monthly_start = payload.get("monthlyStart")
    monthly_end = payload.get("monthlyEnd")
    remark = payload.get("remark")

    if not plate_number or not str(plate_number).strip():
        raise APIError(400, "车牌号不能为空")
    if not owner_name or not str(owner_name).strip():
        raise APIError(400, "业主姓名不能为空")
    if vehicle_type not in {"monthly", "temporary"}:
        raise APIError(400, "车辆类型必须为 monthly 或 temporary")

    trimmed_plate = str(plate_number).strip().upper()
    if not PLATE_REGEX.match(trimmed_plate):
        raise APIError(400, "车牌号格式不正确")

    parsed_monthly_start = parse_date(monthly_start) if monthly_start else None
    parsed_monthly_end = parse_date(monthly_end) if monthly_end else None
    if vehicle_type == "monthly" and (parsed_monthly_start is None or parsed_monthly_end is None):
        raise APIError(400, "月租车辆必须填写有效期")

    return (
        trimmed_plate,
        str(owner_name).strip(),
        vehicle_type,
        parsed_monthly_start,
        parsed_monthly_end,
        str(phone).strip() if phone else None,
        str(remark).strip() if remark else None,
    )


def create_plate(db: Session, payload: dict) -> dict:
    trimmed_plate, owner_name, vehicle_type, monthly_start, monthly_end, phone, remark = _validate_plate_payload(payload)
    duplicate = db.execute(select(Plate.id).where(Plate.plate_number == trimmed_plate)).first()
    if duplicate:
        raise APIError(409, "车牌号已存在")

    plate = Plate(
        plate_number=trimmed_plate,
        owner_name=owner_name,
        phone=phone,
        vehicle_type=vehicle_type,
        monthly_start=monthly_start if vehicle_type == "monthly" else None,
        monthly_end=monthly_end if vehicle_type == "monthly" else None,
        remark=remark,
    )
    db.add(plate)
    db.commit()
    db.refresh(plate)
    return format_plate(plate)


def update_plate(db: Session, plate_id: int, payload: dict) -> dict:
    trimmed_plate, owner_name, vehicle_type, monthly_start, monthly_end, phone, remark = _validate_plate_payload(payload)
    plate = db.get(Plate, plate_id)
    if plate is None:
        raise APIError(404, "车牌记录不存在")

    duplicate = db.execute(
        select(Plate.id).where(Plate.plate_number == trimmed_plate, Plate.id != plate_id)
    ).first()
    if duplicate:
        raise APIError(409, "车牌号与其他记录冲突")

    plate.plate_number = trimmed_plate
    plate.owner_name = owner_name
    plate.phone = phone
    plate.vehicle_type = vehicle_type
    plate.monthly_start = monthly_start if vehicle_type == "monthly" else None
    plate.monthly_end = monthly_end if vehicle_type == "monthly" else None
    plate.remark = remark
    db.commit()
    db.refresh(plate)
    return format_plate(plate)


def delete_plate(db: Session, plate_id: int) -> None:
    plate = db.get(Plate, plate_id)
    if plate is None:
        raise APIError(404, "车牌记录不存在")
    db.delete(plate)
    db.commit()
