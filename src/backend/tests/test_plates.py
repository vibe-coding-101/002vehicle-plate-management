"""车牌管理模块测试 — v0.3.0（全量返回、搜索、排序、车位号、手机号校验）"""


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _create_plate(client, token, plate_number="京A12345", owner_name="张三", **extra):
    """辅助：创建车牌记录"""
    payload = {"plateNumber": plate_number, "ownerName": owner_name, **extra}
    return client.post("/api/v1/plates", headers=_auth(token), json=payload)


# ── 创建车牌 ──────────────────────────────────────────


def test_create_plate_success(client, auth_token):
    response = _create_plate(client, auth_token, phone="13800138000", parkingSpot="A-101", monthlyEnd="2026-04-30", remark="测试")
    body = response.json()
    assert response.status_code == 201
    assert body["code"] == 201
    assert body["data"]["plateNumber"] == "京A12345"
    assert body["data"]["ownerName"] == "张三"
    assert body["data"]["phone"] == "13800138000"
    assert body["data"]["parkingSpot"] == "A-101"
    assert body["data"]["monthlyEnd"] == "2026-04-30"


def test_create_plate_duplicate_returns_409(client, auth_token):
    _create_plate(client, auth_token, plate_number="京B67890", owner_name="李四")
    response = _create_plate(client, auth_token, plate_number="京B67890", owner_name="李四")
    assert response.status_code == 409
    assert response.json()["message"] == "车牌号已存在"


def test_create_green_plate_8_chars_success(client, auth_token):
    """新能源绿牌（8位）新增成功"""
    response = _create_plate(client, auth_token, plate_number="京AD12345", owner_name="新能源车主")
    assert response.status_code == 201
    assert response.json()["data"]["plateNumber"] == "京AD12345"


def test_create_plate_invalid_format_returns_400(client, auth_token):
    response = _create_plate(client, auth_token, plate_number="ABC1234", owner_name="测试")
    assert response.status_code == 400
    assert "格式不正确" in response.json()["message"]


def test_create_plate_missing_owner_name_returns_400(client, auth_token):
    response = client.post(
        "/api/v1/plates",
        headers=_auth(auth_token),
        json={"plateNumber": "京A99999"},
    )
    assert response.status_code == 400
    assert "业主姓名" in response.json()["message"]


def test_create_plate_missing_plate_number_returns_400(client, auth_token):
    response = client.post(
        "/api/v1/plates",
        headers=_auth(auth_token),
        json={"ownerName": "测试"},
    )
    assert response.status_code == 400
    assert "车牌号" in response.json()["message"]


def test_create_plate_auto_uppercase_and_trim(client, auth_token):
    """车牌号自动转大写并去除空格"""
    response = _create_plate(client, auth_token, plate_number=" 京a66666 ", owner_name="格式测试")
    assert response.status_code == 201
    assert response.json()["data"]["plateNumber"] == "京A66666"


def test_create_plate_with_parking_spot(client, auth_token):
    """新增车牌含车位号"""
    response = _create_plate(client, auth_token, plate_number="京C11111", owner_name="车位测试", parkingSpot="B-203")
    assert response.status_code == 201
    assert response.json()["data"]["parkingSpot"] == "B-203"


def test_create_plate_without_vehicle_type(client, auth_token):
    """v0.3.0 不再需要 vehicleType 字段"""
    response = _create_plate(client, auth_token, plate_number="京D22222", owner_name="无类型")
    assert response.status_code == 201
    data = response.json()["data"]
    assert "vehicleType" not in data  # 新版不再返回该字段


def test_phone_validation(client, auth_token):
    """手机号非 11 位返回 400"""
    response = _create_plate(client, auth_token, plate_number="京E33333", owner_name="手机测试", phone="1380013800")
    assert response.status_code == 400
    assert "手机号" in response.json()["message"]


# ── 列表查询（全量返回 + 搜索 + 排序） ─────────────────


def test_list_plates_full_list_no_pagination(client, auth_token):
    """确认全量返回（无分页字段 page/pageSize/total）"""
    _create_plate(client, auth_token, plate_number="京F11111", owner_name="全量1")
    _create_plate(client, auth_token, plate_number="京F22222", owner_name="全量2")

    resp = client.get("/api/v1/plates", headers=_auth(auth_token))
    assert resp.status_code == 200
    body = resp.json()
    assert "list" in body["data"]
    assert isinstance(body["data"]["list"], list)
    # 不应包含分页字段
    assert "page" not in body["data"]
    assert "pageSize" not in body["data"]
    assert "total" not in body["data"]


def test_search_by_plate_number(client, auth_token):
    """按车牌号搜索"""
    _create_plate(client, auth_token, plate_number="京G11111", owner_name="搜索A")
    _create_plate(client, auth_token, plate_number="京G22222", owner_name="搜索B")

    resp = client.get("/api/v1/plates?plateNumber=京G11111", headers=_auth(auth_token))
    assert resp.status_code == 200
    items = resp.json()["data"]["list"]
    assert len(items) >= 1
    assert items[0]["plateNumber"] == "京G11111"


def test_search_by_owner_name(client, auth_token):
    """按业主姓名搜索"""
    _create_plate(client, auth_token, plate_number="京H11111", owner_name="姓名搜索测试")
    _create_plate(client, auth_token, plate_number="京H22222", owner_name="其他业主")

    resp = client.get("/api/v1/plates?ownerName=姓名搜索", headers=_auth(auth_token))
    assert resp.status_code == 200
    items = resp.json()["data"]["list"]
    assert len(items) >= 1
    assert all("姓名搜索" in item["ownerName"] for item in items)


def test_search_by_phone(client, auth_token):
    """按手机号搜索"""
    _create_plate(client, auth_token, plate_number="京J11111", owner_name="手机搜索", phone="13900139000")

    resp = client.get("/api/v1/plates?phone=13900139000", headers=_auth(auth_token))
    assert resp.status_code == 200
    items = resp.json()["data"]["list"]
    assert len(items) >= 1
    assert items[0]["phone"] == "13900139000"


def test_search_by_parking_spot(client, auth_token):
    """按车位号搜索"""
    _create_plate(client, auth_token, plate_number="京K11111", owner_name="车位搜索", parkingSpot="C-305")

    resp = client.get("/api/v1/plates?parkingSpot=C-305", headers=_auth(auth_token))
    assert resp.status_code == 200
    items = resp.json()["data"]["list"]
    assert len(items) >= 1
    assert items[0]["parkingSpot"] == "C-305"


def test_sort_by_parking_spot_asc(client, auth_token):
    """按车位号正序"""
    _create_plate(client, auth_token, plate_number="京L11111", owner_name="排序A", parkingSpot="B-100")
    _create_plate(client, auth_token, plate_number="京L22222", owner_name="排序B", parkingSpot="A-001")

    resp = client.get("/api/v1/plates?sortBy=parking_spot&sortOrder=asc", headers=_auth(auth_token))
    assert resp.status_code == 200
    items = resp.json()["data"]["list"]
    spots = [item["parkingSpot"] for item in items if item["parkingSpot"]]
    if len(spots) >= 2:
        assert spots == sorted(spots)


def test_sort_by_monthly_end_desc(client, auth_token):
    """按到期时间逆序"""
    _create_plate(client, auth_token, plate_number="京M11111", owner_name="到期A", monthlyEnd="2026-04-01")
    _create_plate(client, auth_token, plate_number="京M22222", owner_name="到期B", monthlyEnd="2026-06-30")

    resp = client.get("/api/v1/plates?sortBy=monthly_end&sortOrder=desc", headers=_auth(auth_token))
    assert resp.status_code == 200
    items = resp.json()["data"]["list"]
    ends = [item["monthlyEnd"] for item in items if item["monthlyEnd"]]
    if len(ends) >= 2:
        assert ends == sorted(ends, reverse=True)


# ── 详情、编辑、删除 ──────────────────────────────────


def test_get_plate_detail_success_and_not_found(client, auth_token):
    create = _create_plate(client, auth_token, plate_number="京N12345", owner_name="详情测试")
    plate_id = create.json()["data"]["id"]

    resp = client.get(f"/api/v1/plates/{plate_id}", headers=_auth(auth_token))
    assert resp.status_code == 200
    assert resp.json()["data"]["plateNumber"] == "京N12345"

    resp = client.get("/api/v1/plates/99999", headers=_auth(auth_token))
    assert resp.status_code == 404


def test_update_plate_with_parking_spot(client, auth_token):
    """编辑车牌含车位号"""
    create = _create_plate(client, auth_token, plate_number="京P12345", owner_name="编辑前")
    plate_id = create.json()["data"]["id"]

    resp = client.put(
        f"/api/v1/plates/{plate_id}",
        headers=_auth(auth_token),
        json={"plateNumber": "京P12345", "ownerName": "编辑后", "parkingSpot": "D-401"},
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["ownerName"] == "编辑后"
    assert resp.json()["data"]["parkingSpot"] == "D-401"


def test_update_plate_not_found(client, auth_token):
    resp = client.put(
        "/api/v1/plates/99999",
        headers=_auth(auth_token),
        json={"plateNumber": "京P99999", "ownerName": "不存在"},
    )
    assert resp.status_code == 404


def test_delete_plate_success_and_not_found(client, auth_token):
    create = _create_plate(client, auth_token, plate_number="京Q12345", owner_name="删除测试")
    plate_id = create.json()["data"]["id"]

    resp = client.delete(f"/api/v1/plates/{plate_id}", headers=_auth(auth_token))
    assert resp.status_code == 200
    assert resp.json()["message"] == "车牌删除成功"

    resp = client.get(f"/api/v1/plates/{plate_id}", headers=_auth(auth_token))
    assert resp.status_code == 404

    resp = client.delete("/api/v1/plates/99999", headers=_auth(auth_token))
    assert resp.status_code == 404
