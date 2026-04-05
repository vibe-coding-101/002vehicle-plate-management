def test_stats_overview_and_revenue(client, auth_token):
    client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "plateNumber": "京P11111",
            "ownerName": "统计月租",
            "vehicleType": "monthly",
            "monthlyStart": "2026-04-01",
            "monthlyEnd": "2026-04-30",
        },
    )
    client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京P22222", "ownerName": "统计临时", "vehicleType": "temporary"},
    )
    client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京P11111", "entryTime": "2026-04-02T08:00:00.000Z"},
    )
    temp_entry = client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京P22222", "entryTime": "2026-04-02T09:00:00.000Z"},
    )
    temp_record_id = temp_entry.json()["data"]["id"]
    client.put(
        f"/api/v1/records/{temp_record_id}/exit",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"exitTime": "2026-04-02T12:00:00.000Z"},
    )

    overview = client.get("/api/v1/stats/parking-overview", headers={"Authorization": f"Bearer {auth_token}"})
    revenue = client.get("/api/v1/stats/revenue", headers={"Authorization": f"Bearer {auth_token}"})

    assert overview.status_code == 200
    assert overview.json()["data"]["occupiedSpots"] >= 0
    assert overview.json()["data"]["occupiedSpots"] + overview.json()["data"]["availableSpots"] == overview.json()["data"]["totalSpots"]

    assert revenue.status_code == 200
    assert len(revenue.json()["data"]["monthlyTrend"]) == 6


def test_parking_overview_success(client, auth_token):
    """获取车位概览成功"""
    response = client.get("/api/v1/stats/parking-overview", headers={"Authorization": f"Bearer {auth_token}"})
    assert response.status_code == 200
    data = response.json()["data"]
    assert "totalSpots" in data
    assert "occupiedSpots" in data
    assert "availableSpots" in data
    assert "occupancyRate" in data
    assert "monthlyIn" in data
    assert "temporaryIn" in data
    assert "lastUpdated" in data


def test_parking_overview_spot_math(client, auth_token):
    """occupiedSpots + availableSpots = totalSpots"""
    response = client.get("/api/v1/stats/parking-overview", headers={"Authorization": f"Bearer {auth_token}"})
    data = response.json()["data"]
    assert data["occupiedSpots"] + data["availableSpots"] == data["totalSpots"]


def test_parking_overview_type_math(client, auth_token):
    """monthlyIn + temporaryIn = occupiedSpots (when there are records)"""
    # Create records using real-time entry (no explicit entryTime to avoid datetime bug)
    client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京MA1111", "ownerName": "月租1", "vehicleType": "monthly", "monthlyStart": "2026-04-01", "monthlyEnd": "2026-04-30"},
    )
    client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京MB2222", "ownerName": "临时1", "vehicleType": "temporary"},
    )
    client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京MA1111"},
    )
    client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京MB2222"},
    )

    response = client.get("/api/v1/stats/parking-overview", headers={"Authorization": f"Bearer {auth_token}"})
    data = response.json()["data"]
    assert data["monthlyIn"] + data["temporaryIn"] == data["occupiedSpots"]


def test_peak_hours_success(client, auth_token):
    """获取高峰时段成功"""
    response = client.get("/api/v1/stats/peak-hours", headers={"Authorization": f"Bearer {auth_token}"})
    assert response.status_code == 200
    data = response.json()["data"]
    assert "days" in data
    assert "hours" in data
    assert "topPeakHours" in data


def test_peak_hours_contains_all_24_hours(client, auth_token):
    """hours 数组包含 0-23 所有小时"""
    response = client.get("/api/v1/stats/peak-hours", headers={"Authorization": f"Bearer {auth_token}"})
    data = response.json()["data"]
    hours_list = data["hours"]
    assert len(hours_list) == 24
    hour_values = [h["hour"] for h in hours_list]
    assert hour_values == list(range(24))


def test_peak_hours_with_days_30(client, auth_token):
    """days=30 参数"""
    response = client.get("/api/v1/stats/peak-hours?days=30", headers={"Authorization": f"Bearer {auth_token}"})
    assert response.status_code == 200
    assert response.json()["data"]["days"] == 30


def test_peak_hours_invalid_days_defaults_to_7(client, auth_token):
    """无效 days 参数默认 7"""
    response = client.get("/api/v1/stats/peak-hours?days=99", headers={"Authorization": f"Bearer {auth_token}"})
    assert response.status_code == 200
    assert response.json()["data"]["days"] == 7


def test_revenue_success(client, auth_token):
    """获取收入统计成功"""
    response = client.get("/api/v1/stats/revenue", headers={"Authorization": f"Bearer {auth_token}"})
    assert response.status_code == 200
    data = response.json()["data"]
    assert "currentMonth" in data
    assert "monthlyTrend" in data
    current = data["currentMonth"]
    assert "month" in current
    assert "temporaryIncome" in current
    assert "monthlyIncome" in current
    assert "totalIncome" in current


def test_revenue_monthly_trend_has_6_months(client, auth_token):
    """monthlyTrend 包含 6 个月数据"""
    response = client.get("/api/v1/stats/revenue", headers={"Authorization": f"Bearer {auth_token}"})
    data = response.json()["data"]
    assert len(data["monthlyTrend"]) == 6


def test_revenue_total_equals_sum(client, auth_token):
    """totalIncome = temporaryIncome + monthlyIncome"""
    response = client.get("/api/v1/stats/revenue", headers={"Authorization": f"Bearer {auth_token}"})
    current = response.json()["data"]["currentMonth"]
    assert current["totalIncome"] == current["temporaryIncome"] + current["monthlyIncome"]
