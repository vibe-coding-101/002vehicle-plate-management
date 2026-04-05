from __future__ import annotations


def calculate_fee(duration_minutes: int, vehicle_type: str, settings: dict) -> dict:
    free_duration_minutes = settings.get("free_duration_minutes", 15)
    temp_first_hour_rate = settings.get("temp_first_hour_rate", 5)
    temp_addon_hour_rate = settings.get("temp_addon_hour_rate", 3)

    if vehicle_type == "monthly":
        return {"fee": 0, "feeDetail": None}

    if duration_minutes <= free_duration_minutes:
        return {
            "fee": 0,
            "feeDetail": {
                "freeMinutes": free_duration_minutes,
                "billableMinutes": 0,
                "firstHourRate": temp_first_hour_rate,
                "addonHourRate": temp_addon_hour_rate,
                "addonHours": 0,
                "total": 0,
            },
        }

    billable_minutes = duration_minutes - free_duration_minutes
    total = temp_first_hour_rate
    remaining_minutes = billable_minutes - 60
    addon_hours = 0

    if remaining_minutes > 0:
        addon_hours = (remaining_minutes + 59) // 60
        total += addon_hours * temp_addon_hour_rate

    return {
        "fee": total,
        "feeDetail": {
            "freeMinutes": free_duration_minutes,
            "billableMinutes": billable_minutes,
            "firstHourRate": temp_first_hour_rate,
            "addonHourRate": temp_addon_hour_rate,
            "addonHours": addon_hours,
            "total": total,
        },
    }
