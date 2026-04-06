from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class PlatePayload(BaseModel):
    plateNumber: str | None = None
    ownerName: str | None = None
    phone: str | None = None
    parkingSpot: str | None = None
    monthlyStart: str | None = None
    monthlyEnd: str | None = None
    remark: str | None = None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str | None) -> str | None:
        if v is not None and v != "":
            import re

            if not re.match(r"^1[3-9]\d{9}$", v):
                raise ValueError("手机号格式不正确，需为11位且以1开头")
        return v
