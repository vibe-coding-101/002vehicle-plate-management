from __future__ import annotations

import time

from app.core.exceptions import APIError

login_attempts: dict[str, dict[str, float]] = {}


def check_login_limit(username: str) -> None:
    record = login_attempts.get(username)
    if not record:
        return

    lock_until = record.get("lock_until", 0)
    if lock_until > time.time():
        remain_minutes = int((lock_until - time.time() + 59) // 60)
        raise APIError(429, f"账户已锁定，请 {remain_minutes} 分钟后重试")


def record_login_failure(username: str) -> None:
    record = login_attempts.get(username, {"count": 0, "lock_until": 0})
    record["count"] = record.get("count", 0) + 1
    if record["count"] >= 5:
        record["lock_until"] = time.time() + 15 * 60
        record["count"] = 0
    login_attempts[username] = record


def record_login_success(username: str) -> None:
    login_attempts.pop(username, None)
