from __future__ import annotations

from pydantic import BaseModel


class RecordCreatePayload(BaseModel):
    plateNumber: str | None = None
    entryTime: str | None = None


class RecordExitPayload(BaseModel):
    exitTime: str | None = None


class RecordPlateExitPayload(BaseModel):
    plateNumber: str | None = None
    exitTime: str | None = None
