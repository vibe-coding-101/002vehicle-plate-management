from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


def _is_sqlite(database_url: str) -> bool:
    return database_url.startswith("sqlite")


settings = get_settings()
engine = create_engine(
    settings.database_url,
    future=True,
    pool_pre_ping=not _is_sqlite(settings.database_url),
    connect_args={"check_same_thread": False} if _is_sqlite(settings.database_url) else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_session() -> Session:
    return SessionLocal()
