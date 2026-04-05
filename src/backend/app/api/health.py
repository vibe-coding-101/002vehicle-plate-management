from __future__ import annotations

from fastapi import APIRouter

from app.core.responses import success_response

router = APIRouter()


@router.get("/health")
def health_check():
    return success_response({"status": "ok"})
