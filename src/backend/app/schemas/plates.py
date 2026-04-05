from __future__ import annotations

from pydantic import BaseModel


class PlatePayload(BaseModel):
    plateNumber: str | None = None
    ownerName: str | None = None
    phone: str | None = None
    vehicleType: str | None = None
    monthlyStart: str | None = None
    monthlyEnd: str | None = None
    remark: str | None = None
