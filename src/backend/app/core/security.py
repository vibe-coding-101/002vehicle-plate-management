from __future__ import annotations

import hashlib
import hmac
import os
from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import get_settings
from app.core.exceptions import APIError

try:
    import bcrypt  # type: ignore
except Exception:  # pragma: no cover - optional compatibility dependency
    bcrypt = None


def _parse_expiry(value: str) -> timedelta:
    if value.isdigit():
        return timedelta(seconds=int(value))

    unit = value[-1].lower()
    amount = int(value[:-1])
    mapping = {"m": "minutes", "h": "hours", "d": "days", "s": "seconds"}
    if unit not in mapping:
        raise ValueError(f"Unsupported JWT_EXPIRES_IN value: {value}")
    return timedelta(**{mapping[unit]: amount})


def password_to_hash(password: str) -> str:
    iterations = 600_000
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    if stored_hash.startswith("$2") and bcrypt:
        return bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8"))

    if not stored_hash.startswith("pbkdf2_sha256$"):
        return False

    _, iterations, salt_hex, digest_hex = stored_hash.split("$", 3)
    expected = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        int(iterations),
    )
    return hmac.compare_digest(expected.hex(), digest_hex)


def build_token(payload: dict) -> tuple[str, int]:
    settings = get_settings()
    expires_delta = _parse_expiry(settings.jwt_expires_in)
    expires_at = datetime.now(UTC) + expires_delta
    # 确保 payload 包含 role 字段，默认 "user"
    token_payload = {**payload, "exp": expires_at}
    if "role" not in token_payload:
        token_payload["role"] = "user"
    token = jwt.encode(token_payload, settings.jwt_secret, algorithm="HS256")
    return token, int(expires_delta.total_seconds())


def decode_token(token: str) -> dict:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise APIError(401, "认证已过期，请重新登录") from exc
