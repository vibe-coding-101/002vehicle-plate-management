from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

TEST_DB_DIR = Path(tempfile.mkdtemp(prefix="vpm-tests-"))
os.environ["JWT_SECRET"] = "test-secret-key-for-pytest-at-least-32-bytes-long"
os.environ["JWT_EXPIRES_IN"] = "24h"
os.environ["DATABASE_URL"] = f"sqlite+pysqlite:///{TEST_DB_DIR / 'test.sqlite'}"
os.environ["ADMIN_DEFAULT_PASSWORD"] = "admin123"
os.environ["NODE_ENV"] = "test"
os.environ["CORS_ORIGIN"] = "http://localhost:5173"

from fastapi.testclient import TestClient

from app.db.init_db import reset_database
from app.db.session import SessionLocal
from app.main import app
from app.middleware.login_limiter import login_attempts


@pytest.fixture(autouse=True)
def setup_database():
    login_attempts.clear()
    reset_database()
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def auth_token(client) -> str:
    response = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
    assert response.status_code == 200
    return response.json()["data"]["token"]
