from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import APIError
from app.models import Setting

CAMEL_TO_SNAKE = {
    "totalSpots": "total_spots",
    "monthlyRate": "monthly_rate",
    "tempFirstHourRate": "temp_first_hour_rate",
    "tempAddonHourRate": "temp_addon_hour_rate",
    "freeDurationMinutes": "free_duration_minutes",
}

SNAKE_TO_CAMEL = {value: key for key, value in CAMEL_TO_SNAKE.items()}


def get_settings_values(db: Session) -> dict:
    rows = db.execute(select(Setting)).scalars().all()
    values = {}
    for row in rows:
        camel_key = SNAKE_TO_CAMEL.get(row.key)
        if camel_key:
            values[camel_key] = float(row.value)
    return values


def get_settings_map(db: Session) -> dict:
    rows = db.execute(select(Setting)).scalars().all()
    return {row.key: float(row.value) for row in rows}


def update_settings(db: Session, payload: dict) -> dict:
    for camel_key, value in payload.items():
        snake_key = CAMEL_TO_SNAKE.get(camel_key)
        if snake_key is None:
            raise APIError(400, f"未知的设置项: {camel_key}")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise APIError(400, f"{camel_key} 必须为数字")
        if camel_key == "totalSpots" and (int(value) != value or value < 1):
            raise APIError(400, "车位总数必须为正整数")
        if camel_key == "freeDurationMinutes" and (int(value) != value or value < 0):
            raise APIError(400, "免费时长必须为非负整数")
        if camel_key in {"monthlyRate", "tempFirstHourRate", "tempAddonHourRate"} and value < 0:
            raise APIError(400, f"{camel_key} 不能为负数")

    rows = {row.key: row for row in db.execute(select(Setting)).scalars()}
    for camel_key, value in payload.items():
        row = rows[CAMEL_TO_SNAKE[camel_key]]
        row.value = str(value)
    db.commit()
    return get_settings_values(db)
