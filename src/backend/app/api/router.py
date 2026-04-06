from __future__ import annotations

from fastapi import APIRouter

from app.api import auth, health, plates, records, settings, stats, users

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(plates.router)
api_router.include_router(records.router)
api_router.include_router(settings.router)
api_router.include_router(stats.router)
