from __future__ import annotations

import re
from datetime import timedelta

from sqlalchemy import Integer, or_, select
from sqlalchemy.orm import Session

from app.core.dates import format_date, format_datetime, parse_date, utcnow
from app.core.exceptions import APIError
from app.models import Plate

_PLATE_ACTIVE = Plate.deleted_at.is_(None)

PLATE_REGEX = re.compile(r"^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤川青藏琼宁][A-Z][A-Z0-9]{5,6}$")
PHONE_REGEX = re.compile(r"^1[3-9]\d{9}$")


def format_plate(plate: Plate) -> dict:
    return {
        "id": plate.id,
        "plateNumber": plate.plate_number,
        "ownerName": plate.owner_name,
        "phone": plate.phone,
        "parkingSpot": plate.parking_spot,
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
        .where(_PLATE_ACTIVE, Plate.plate_number.like(f"{q.strip()}%"))
        .order_by(Plate.plate_number)
        .limit(safe_limit)
    ).scalars()
    return [
        {
            "id": row.id,
            "plateNumber": row.plate_number,
            "ownerName": row.owner_name,
            "parkingSpot": row.parking_spot,
        }
        for row in rows
    ]


def list_plates(
    db: Session,
    plate_number: str | None = None,
    owner_name: str | None = None,
    phone: str | None = None,
    parking_spot: str | None = None,
    sort_by: str | None = None,
    sort_order: str | None = None,
) -> dict:
    """全量返回车牌列表，支持多字段搜索和排序。"""
    filters = []
    if plate_number and plate_number.strip():
        filters.append(Plate.plate_number.like(f"%{plate_number.strip()}%"))
    if owner_name and owner_name.strip():
        filters.append(Plate.owner_name.like(f"%{owner_name.strip()}%"))
    if phone and phone.strip():
        filters.append(Plate.phone.like(f"%{phone.strip()}%"))
    if parking_spot and parking_spot.strip():
        filters.append(Plate.parking_spot.like(f"%{parking_spot.strip()}%"))

    query = select(Plate).where(_PLATE_ACTIVE, *filters)

    # 排序
    if sort_by == "parkingSpot":
        sort_expr = Plate.parking_spot.cast(Integer)
        if sort_order == "desc":
            query = query.order_by(sort_expr.desc().nulls_last())
        else:
            query = query.order_by(sort_expr.asc().nulls_last())
    elif sort_by == "monthlyEnd":
        sort_column = Plate.monthly_end
        if sort_order == "desc":
            query = query.order_by(sort_column.desc().nulls_last())
        else:
            query = query.order_by(sort_column.asc().nulls_last())
    else:
        query = query.order_by(Plate.created_at.desc())

    rows = db.execute(query).scalars()
    return {"list": [format_plate(row) for row in rows]}


def get_plate_detail(db: Session, plate_id: int) -> dict:
    plate = db.get(Plate, plate_id)
    if plate is None or plate.deleted_at is not None:
        raise APIError(404, "车牌记录不存在")
    return format_plate(plate)


def _validate_plate_payload(payload: dict) -> tuple[str, str, str | None, object | None, object | None, str | None]:
    plate_number = payload.get("plateNumber")
    owner_name = payload.get("ownerName")
    phone = payload.get("phone")
    parking_spot = payload.get("parkingSpot")
    monthly_start = payload.get("monthlyStart")
    monthly_end = payload.get("monthlyEnd")
    remark = payload.get("remark")

    if not plate_number or not str(plate_number).strip():
        raise APIError(400, "车牌号不能为空")
    if not owner_name or not str(owner_name).strip():
        raise APIError(400, "业主姓名不能为空")

    trimmed_plate = str(plate_number).strip().upper()
    if not PLATE_REGEX.match(trimmed_plate):
        raise APIError(400, "车牌号格式不正确")

    # 手机号 11 位校验
    cleaned_phone = str(phone).strip() if phone else None
    if cleaned_phone:
        if len(cleaned_phone) != 11 or not PHONE_REGEX.match(cleaned_phone):
            raise APIError(400, "手机号格式不正确，需为11位且以1开头")

    parsed_monthly_start = parse_date(monthly_start) if monthly_start else None
    parsed_monthly_end = parse_date(monthly_end) if monthly_end else None

    if parsed_monthly_start and parsed_monthly_end:
        if parsed_monthly_end < parsed_monthly_start + timedelta(days=30):
            raise APIError(400, "有效期结束时间至少比起始时间大一个月")

    return (
        trimmed_plate,
        str(owner_name).strip(),
        cleaned_phone,
        parsed_monthly_start,
        parsed_monthly_end,
        str(remark).strip() if remark else None,
        str(parking_spot).strip() if parking_spot else None,
    )


def create_plate(db: Session, payload: dict) -> dict:
    trimmed_plate, owner_name, phone, monthly_start, monthly_end, remark, parking_spot = _validate_plate_payload(payload)
    duplicate = db.execute(select(Plate.id).where(_PLATE_ACTIVE, Plate.plate_number == trimmed_plate)).first()
    if duplicate:
        raise APIError(409, "车牌号已存在")
    if parking_spot:
        spot_dup = db.execute(select(Plate.id).where(_PLATE_ACTIVE, Plate.parking_spot == parking_spot)).first()
        if spot_dup:
            raise APIError(409, f"车位号 {parking_spot} 已被占用")

    plate = Plate(
        plate_number=trimmed_plate,
        owner_name=owner_name,
        phone=phone,
        parking_spot=parking_spot,
        monthly_start=monthly_start,
        monthly_end=monthly_end,
        remark=remark,
    )
    db.add(plate)
    db.commit()
    db.refresh(plate)
    return format_plate(plate)


def update_plate(db: Session, plate_id: int, payload: dict) -> dict:
    trimmed_plate, owner_name, phone, monthly_start, monthly_end, remark, parking_spot = _validate_plate_payload(payload)
    plate = db.get(Plate, plate_id)
    if plate is None or plate.deleted_at is not None:
        raise APIError(404, "车牌记录不存在")

    duplicate = db.execute(
        select(Plate.id).where(_PLATE_ACTIVE, Plate.plate_number == trimmed_plate, Plate.id != plate_id)
    ).first()
    if duplicate:
        raise APIError(409, "车牌号与其他记录冲突")
    if parking_spot:
        spot_dup = db.execute(
            select(Plate.id).where(_PLATE_ACTIVE, Plate.parking_spot == parking_spot, Plate.id != plate_id)
        ).first()
        if spot_dup:
            raise APIError(409, f"车位号 {parking_spot} 已被占用")

    plate.plate_number = trimmed_plate
    plate.owner_name = owner_name
    plate.phone = phone
    plate.parking_spot = parking_spot
    plate.monthly_start = monthly_start
    plate.monthly_end = monthly_end
    plate.remark = remark
    db.commit()
    db.refresh(plate)
    return format_plate(plate)


def delete_plate(db: Session, plate_id: int) -> None:
    plate = db.get(Plate, plate_id)
    if plate is None or plate.deleted_at is not None:
        raise APIError(404, "车牌记录不存在")
    plate.deleted_at = utcnow()
    db.commit()


def batch_delete_plates(db: Session, ids: list[int]) -> None:
    if not ids:
        raise APIError(400, "请选择要删除的车牌")
    plates = db.execute(select(Plate).where(_PLATE_ACTIVE, Plate.id.in_(ids))).scalars().all()
    found_ids = {p.id for p in plates}
    missing = set(ids) - found_ids
    if missing:
        raise APIError(404, f"车牌记录不存在: {missing}")
    now = utcnow()
    for plate in plates:
        plate.deleted_at = now
    db.commit()
