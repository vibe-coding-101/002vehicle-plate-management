from app.utils.fee import calculate_fee


def test_monthly_vehicle_fee_is_zero():
    result = calculate_fee(120, "monthly", {"free_duration_minutes": 15, "temp_first_hour_rate": 5, "temp_addon_hour_rate": 3})
    assert result["fee"] == 0
    assert result["feeDetail"] is None


def test_temporary_vehicle_fee_uses_first_and_addon_hours():
    result = calculate_fee(210, "temporary", {"free_duration_minutes": 15, "temp_first_hour_rate": 5, "temp_addon_hour_rate": 3})
    assert result["fee"] == 14
    assert result["feeDetail"]["addonHours"] == 3
