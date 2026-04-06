from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta


def utcnow() -> datetime:
    return datetime.now(UTC)


def parse_datetime(value: str) -> datetime:
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def ensure_aware(dt: datetime) -> datetime:
    """如果 datetime 是 naive（无时区信息），补上 UTC 时区。

    SQLite 存储 datetime 时会丢失时区信息，读回后变为 naive datetime。
    使用此函数确保从数据库读回的 datetime 始终是 timezone-aware 的。
    """
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def format_datetime(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def format_datetime_local(value: datetime | None, tz_offset: int = 0) -> str:
    """将 UTC 时间按 tz_offset 转换为本地时间并格式化。

    tz_offset 为 JavaScript Date.getTimezoneOffset() 的返回值，
    例如 UTC+8 返回 -480，转换公式: local = utc - offset。
    """
    if value is None:
        return ""
    dt = value.astimezone(UTC)
    if tz_offset:
        dt = dt + timedelta(minutes=-tz_offset)
    return dt.strftime("%Y-%m-%d %H:%M")


def parse_date(value: str) -> date:
    return date.fromisoformat(value.strip())


def format_date(value: date | None) -> str | None:
    return value.isoformat() if value else None


def day_range(start_date: str | None, end_date: str | None) -> tuple[datetime | None, datetime | None]:
    start = datetime.combine(parse_date(start_date), time.min, tzinfo=UTC) if start_date else None
    end = (
        datetime.combine(parse_date(end_date), time.max, tzinfo=UTC).replace(microsecond=999000)
        if end_date
        else None
    )
    return start, end


def month_bounds(reference: date) -> tuple[date, date, date]:
    month_start = reference.replace(day=1)
    next_month = (
        month_start.replace(year=month_start.year + 1, month=1)
        if month_start.month == 12
        else month_start.replace(month=month_start.month + 1)
    )
    month_end = next_month - timedelta(days=1)
    return month_start, month_end, next_month
