from __future__ import annotations

from pydantic import BaseModel, Field


class UpdateSettingsPayload(BaseModel):
    totalSpots: float | None = None
    monthlyRate: float | None = None
    tempFirstHourRate: float | None = None
    tempAddonHourRate: float | None = None
    freeDurationMinutes: float | None = None
