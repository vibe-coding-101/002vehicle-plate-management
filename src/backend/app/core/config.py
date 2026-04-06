from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def _load_env() -> None:
    backend_dir = Path(__file__).resolve().parents[2]
    env_paths: list[Path] = []
    seen_paths: set[Path] = set()

    for env_path in [Path.cwd() / ".env", *(directory / ".env" for directory in (backend_dir, *backend_dir.parents))]:
        if env_path in seen_paths:
            continue
        seen_paths.add(env_path)
        env_paths.append(env_path)

    for env_path in env_paths:
        _load_env_file(env_path)


def _db_path_to_url(db_path: str | None) -> str:
    if not db_path:
        return "postgresql+psycopg2://postgres:postgres@localhost:5432/vehicle_plate_management"
    if db_path == ":memory:":
        return "sqlite+pysqlite:///:memory:"
    return f"sqlite+pysqlite:///{Path(db_path).resolve()}"


@dataclass(frozen=True)
class Settings:
    app_name: str
    node_env: str
    port: int
    api_prefix: str
    cors_origin: str
    jwt_secret: str
    jwt_expires_in: str
    database_url: str
    admin_default_password: str


def validate_settings(s: Settings) -> None:
    """启动时校验关键配置，缺失则立即报错终止。"""
    if not s.jwt_secret:
        raise RuntimeError("JWT_SECRET 环境变量不能为空，请在 .env 中设置")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    _load_env()
    s = Settings(
        app_name="Vehicle Plate Management",
        node_env=os.getenv("NODE_ENV", "development"),
        port=int(os.getenv("PORT", "3000")),
        api_prefix="/api/v1",
        cors_origin=os.getenv("CORS_ORIGIN", "http://localhost:5173"),
        jwt_secret=os.getenv("JWT_SECRET", ""),
        jwt_expires_in=os.getenv("JWT_EXPIRES_IN", "24h"),
        database_url=os.getenv("DATABASE_URL") or _db_path_to_url(os.getenv("DB_PATH")),
        admin_default_password=os.getenv("ADMIN_DEFAULT_PASSWORD", "admin123"),
    )
    validate_settings(s)
    return s
