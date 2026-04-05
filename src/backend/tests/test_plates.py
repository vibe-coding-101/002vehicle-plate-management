def test_create_plate_success(client, auth_token):
    response = client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "plateNumber": "京A12345",
            "ownerName": "张三",
            "phone": "13800138000",
            "vehicleType": "monthly",
            "monthlyStart": "2026-04-01",
            "monthlyEnd": "2026-04-30",
            "remark": "测试月租",
        },
    )
    body = response.json()

    assert response.status_code == 201
    assert body["code"] == 201
    assert body["data"]["plateNumber"] == "京A12345"
    assert body["data"]["vehicleType"] == "monthly"


def test_create_plate_duplicate_returns_409(client, auth_token):
    payload = {
        "plateNumber": "京B67890",
        "ownerName": "李四",
        "vehicleType": "temporary",
    }
    client.post("/api/v1/plates", headers={"Authorization": f"Bearer {auth_token}"}, json=payload)
    response = client.post("/api/v1/plates", headers={"Authorization": f"Bearer {auth_token}"}, json=payload)

    assert response.status_code == 409
    assert response.json()["message"] == "车牌号已存在"


def test_list_plates_supports_keyword_search(client, auth_token):
    client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京C11111", "ownerName": "王五", "vehicleType": "temporary"},
    )

    response = client.get("/api/v1/plates?keyword=王五", headers={"Authorization": f"Bearer {auth_token}"})
    body = response.json()

    assert response.status_code == 200
    assert body["data"]["total"] >= 1
    assert body["data"]["list"][0]["ownerName"] == "王五"


def test_create_temporary_plate_success(client, auth_token):
    response = client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "plateNumber": "京D55555",
            "ownerName": "赵六",
            "vehicleType": "temporary",
        },
    )
    body = response.json()
    assert response.status_code == 201
    assert body["data"]["vehicleType"] == "temporary"
    assert body["data"]["monthlyStart"] is None
    assert body["data"]["monthlyEnd"] is None


def test_create_green_plate_8_chars_success(client, auth_token):
    """新能源绿牌（8位）新增成功"""
    response = client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "plateNumber": "京AD12345",
            "ownerName": "新能源车主",
            "vehicleType": "temporary",
        },
    )
    body = response.json()
    assert response.status_code == 201
    assert body["data"]["plateNumber"] == "京AD12345"


def test_create_plate_invalid_format_returns_400(client, auth_token):
    response = client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "plateNumber": "ABC1234",
            "ownerName": "测试",
            "vehicleType": "temporary",
        },
    )
    assert response.status_code == 400
    assert "格式不正确" in response.json()["message"]


def test_create_plate_missing_owner_name_returns_400(client, auth_token):
    response = client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "plateNumber": "京A99999",
            "vehicleType": "temporary",
        },
    )
    assert response.status_code == 400
    assert "业主姓名" in response.json()["message"]


def test_create_plate_missing_plate_number_returns_400(client, auth_token):
    response = client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "ownerName": "测试",
            "vehicleType": "temporary",
        },
    )
    assert response.status_code == 400
    assert "车牌号" in response.json()["message"]


def test_create_plate_invalid_vehicle_type_returns_400(client, auth_token):
    response = client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "plateNumber": "京A88888",
            "ownerName": "测试",
            "vehicleType": "invalid_type",
        },
    )
    assert response.status_code == 400
    assert "车辆类型" in response.json()["message"]


def test_create_monthly_plate_missing_dates_returns_400(client, auth_token):
    response = client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "plateNumber": "京A77777",
            "ownerName": "月租测试",
            "vehicleType": "monthly",
        },
    )
    assert response.status_code == 400
    assert "有效期" in response.json()["message"]


def test_create_plate_auto_uppercase_and_trim(client, auth_token):
    """车牌号自动转大写并去除空格"""
    response = client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "plateNumber": " 京a66666 ",
            "ownerName": "格式测试",
            "vehicleType": "temporary",
        },
    )
    body = response.json()
    assert response.status_code == 201
    assert body["data"]["plateNumber"] == "京A66666"


def test_list_plates_with_pagination_and_filters(client, auth_token):
    """获取列表成功（分页、搜索、筛选）"""
    client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京E11111", "ownerName": "分页测试1", "vehicleType": "temporary"},
    )
    client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京E22222", "ownerName": "分页测试2", "vehicleType": "monthly", "monthlyStart": "2026-04-01", "monthlyEnd": "2026-04-30"},
    )

    # Test pagination
    resp = client.get("/api/v1/plates?page=1&pageSize=10", headers={"Authorization": f"Bearer {auth_token}"})
    assert resp.status_code == 200
    assert resp.json()["data"]["page"] == 1
    assert resp.json()["data"]["pageSize"] == 10
    assert resp.json()["data"]["total"] >= 2

    # Test vehicleType filter
    resp = client.get("/api/v1/plates?vehicleType=monthly", headers={"Authorization": f"Bearer {auth_token}"})
    assert resp.status_code == 200
    for item in resp.json()["data"]["list"]:
        assert item["vehicleType"] == "monthly"


def test_get_plate_detail_success_and_not_found(client, auth_token):
    create = client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京F12345", "ownerName": "详情测试", "vehicleType": "temporary"},
    )
    plate_id = create.json()["data"]["id"]

    # Detail success
    resp = client.get(f"/api/v1/plates/{plate_id}", headers={"Authorization": f"Bearer {auth_token}"})
    assert resp.status_code == 200
    assert resp.json()["data"]["plateNumber"] == "京F12345"

    # Not found
    resp = client.get("/api/v1/plates/99999", headers={"Authorization": f"Bearer {auth_token}"})
    assert resp.status_code == 404


def test_update_plate_success_and_not_found(client, auth_token):
    create = client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京G12345", "ownerName": "编辑前", "vehicleType": "temporary"},
    )
    plate_id = create.json()["data"]["id"]

    # Update success
    resp = client.put(
        f"/api/v1/plates/{plate_id}",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京G12345", "ownerName": "编辑后", "vehicleType": "temporary"},
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["ownerName"] == "编辑后"

    # Update not found
    resp = client.put(
        "/api/v1/plates/99999",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京G99999", "ownerName": "不存在", "vehicleType": "temporary"},
    )
    assert resp.status_code == 404


def test_delete_plate_success_and_not_found(client, auth_token):
    create = client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京H12345", "ownerName": "删除测试", "vehicleType": "temporary"},
    )
    plate_id = create.json()["data"]["id"]

    # Delete success
    resp = client.delete(f"/api/v1/plates/{plate_id}", headers={"Authorization": f"Bearer {auth_token}"})
    assert resp.status_code == 200
    assert resp.json()["message"] == "车牌删除成功"

    # Verify deleted
    resp = client.get(f"/api/v1/plates/{plate_id}", headers={"Authorization": f"Bearer {auth_token}"})
    assert resp.status_code == 404

    # Delete not found
    resp = client.delete("/api/v1/plates/99999", headers={"Authorization": f"Bearer {auth_token}"})
    assert resp.status_code == 404
