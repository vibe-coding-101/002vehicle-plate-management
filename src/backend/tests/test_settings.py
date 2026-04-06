def test_get_settings(client, auth_token):
    response = client.get("/api/v1/settings", headers={"Authorization": f"Bearer {auth_token}"})
    body = response.json()

    assert response.status_code == 200
    assert body["data"]["totalSpots"] == 100
    assert body["data"]["monthlyRate"] == 200


def test_update_settings(client, auth_token):
    response = client.put(
        "/api/v1/settings",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"totalSpots": 200, "tempFirstHourRate": 8},
    )
    body = response.json()

    assert response.status_code == 200
    assert body["data"]["totalSpots"] == 200
    assert body["data"]["tempFirstHourRate"] == 8


def test_update_settings_rejects_invalid_value(client, auth_token):
    response = client.put(
        "/api/v1/settings",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"totalSpots": -1},
    )
    assert response.status_code == 400
    assert "正整数" in response.json()["message"]


def test_update_total_spots_success(client, auth_token):
    """更新车位总数成功"""
    response = client.put(
        "/api/v1/settings",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"totalSpots": 150},
    )
    assert response.status_code == 200
    assert response.json()["data"]["totalSpots"] == 150


def test_update_monthly_rate_success(client, auth_token):
    """更新收费费率成功"""
    response = client.put(
        "/api/v1/settings",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"monthlyRate": 300},
    )
    assert response.status_code == 200
    assert response.json()["data"]["monthlyRate"] == 300


def test_update_free_duration_success(client, auth_token):
    """更新免费时长成功"""
    response = client.put(
        "/api/v1/settings",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"freeDurationMinutes": 30},
    )
    assert response.status_code == 200
    assert response.json()["data"]["freeDurationMinutes"] == 30


def test_update_total_spots_zero_returns_400(client, auth_token):
    """totalSpots 为0返回400"""
    response = client.put(
        "/api/v1/settings",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"totalSpots": 0},
    )
    assert response.status_code == 400


def test_update_monthly_rate_negative_returns_400(client, auth_token):
    """monthlyRate 为负数返回400"""
    response = client.put(
        "/api/v1/settings",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"monthlyRate": -10},
    )
    assert response.status_code == 400
    assert "负数" in response.json()["message"]


def test_update_free_duration_negative_returns_400(client, auth_token):
    """freeDurationMinutes 为负数返回400"""
    response = client.put(
        "/api/v1/settings",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"freeDurationMinutes": -5},
    )
    assert response.status_code == 400


def test_update_settings_non_number_returns_400(client, auth_token):
    """值为非数字类型返回400"""
    response = client.put(
        "/api/v1/settings",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"totalSpots": "not_a_number"},
    )
    assert response.status_code == 400


def test_update_settings_unknown_key_returns_400(client, auth_token):
    """未知设置项返回400"""
    response = client.put(
        "/api/v1/settings",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"unknownSetting": 100},
    )
    assert response.status_code == 400
    assert "至少" in response.json()["message"] or "未知" in response.json()["message"]


def test_partial_update_preserves_other_settings(client, auth_token):
    """部分更新不影响其他设置项"""
    # Get original
    original = client.get("/api/v1/settings", headers={"Authorization": f"Bearer {auth_token}"})
    original_rate = original.json()["data"]["monthlyRate"]

    # Update only totalSpots
    client.put(
        "/api/v1/settings",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"totalSpots": 80},
    )

    # Verify monthlyRate unchanged
    updated = client.get("/api/v1/settings", headers={"Authorization": f"Bearer {auth_token}"})
    assert updated.json()["data"]["monthlyRate"] == original_rate
    assert updated.json()["data"]["totalSpots"] == 80
