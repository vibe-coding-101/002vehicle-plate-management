from app.models import Record


def test_create_unregistered_record(client, auth_token):
    response = client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京Z99999"},
    )
    body = response.json()

    assert response.status_code == 201
    assert body["data"]["vehicleType"] == "unregistered"
    assert body["data"]["registered"] is False


def test_duplicate_check_in_returns_existing_record(client, auth_token):
    client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京M11111"},
    )
    response = client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京M11111"},
    )

    assert response.status_code == 409
    assert response.json()["data"]["existingRecord"]["plateNumber"] == "京M11111"


def test_exit_record_calculates_fee(client, auth_token, db_session):
    create_response = client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京N22222", "entryTime": "2026-04-02T08:00:00.000Z"},
    )
    record_id = create_response.json()["data"]["id"]

    record = db_session.get(Record, record_id)
    record.vehicle_type = "temporary"
    db_session.commit()

    response = client.put(
        f"/api/v1/records/{record_id}/exit",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"exitTime": "2026-04-02T11:30:00.000Z"},
    )
    body = response.json()

    assert response.status_code == 200
    assert body["data"]["durationMinutes"] == 210
    assert body["data"]["fee"] == 14
    assert body["data"]["feeDetail"]["total"] == 14


def test_exit_record_by_plate_number(client, auth_token, db_session):
    create_response = client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京P33333", "entryTime": "2026-04-02T08:00:00.000Z"},
    )
    record_id = create_response.json()["data"]["id"]

    record = db_session.get(Record, record_id)
    record.vehicle_type = "temporary"
    db_session.commit()

    response = client.post(
        "/api/v1/records/exit",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京P33333", "exitTime": "2026-04-02T10:00:00.000Z"},
    )
    body = response.json()

    assert response.status_code == 200
    assert body["data"]["plateNumber"] == "京P33333"
    assert body["data"]["status"] == "out"
    assert body["data"]["durationMinutes"] == 120


def test_exit_record_by_plate_requires_active_record(client, auth_token):
    response = client.post(
        "/api/v1/records/exit",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京Q44444"},
    )

    assert response.status_code == 404
    assert response.json()["message"] == "该车牌当前无在场记录"


def test_create_record_with_registered_plate(client, auth_token):
    """已登记车牌进场成功"""
    client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京R12345", "ownerName": "登记车主", "vehicleType": "temporary"},
    )
    response = client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京R12345"},
    )
    body = response.json()
    assert response.status_code == 201
    assert body["data"]["vehicleType"] == "registered"
    assert body["data"]["registered"] is True
    assert body["data"]["plateId"] is not None


def test_create_record_with_custom_entry_time(client, auth_token):
    """指定进场时间"""
    response = client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京S12345", "entryTime": "2026-04-03T14:30:00.000Z"},
    )
    body = response.json()
    assert response.status_code == 201
    assert body["data"]["entryTime"] is not None


def test_exit_monthly_vehicle_fee_is_zero(client, auth_token):
    """月租车辆出场费用为0"""
    client.post(
        "/api/v1/plates",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "plateNumber": "京T12345",
            "ownerName": "月租车",
            "vehicleType": "monthly",
            "monthlyStart": "2026-04-01",
            "monthlyEnd": "2026-04-30",
        },
    )
    create = client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京T12345"},
    )
    record_id = create.json()["data"]["id"]

    response = client.put(
        f"/api/v1/records/{record_id}/exit",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={},
    )
    body = response.json()
    assert response.status_code == 200
    assert body["data"]["fee"] == 0


def test_exit_record_not_found_returns_404(client, auth_token):
    """记录不存在返回404（用record_id方式）"""
    response = client.put(
        "/api/v1/records/99999/exit",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={},
    )
    assert response.status_code == 404
    assert "不存在" in response.json()["message"]


def test_exit_already_exited_record_returns_400(client, auth_token):
    """已出场记录再次出场返回400"""
    create = client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京U12345"},
    )
    record_id = create.json()["data"]["id"]

    # First exit
    client.put(
        f"/api/v1/records/{record_id}/exit",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={},
    )
    # Second exit should fail
    response = client.put(
        f"/api/v1/records/{record_id}/exit",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={},
    )
    assert response.status_code == 400
    assert "已出场" in response.json()["message"]


def test_exit_time_before_entry_time_returns_400(client, auth_token, db_session):
    """出场时间早于进场时间返回400"""
    create = client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京V12345"},
    )
    record_id = create.json()["data"]["id"]

    # Manually set vehicle_type to temporary to avoid monthly free
    record = db_session.get(Record, record_id)
    record.vehicle_type = "temporary"
    db_session.commit()

    response = client.put(
        f"/api/v1/records/{record_id}/exit",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"exitTime": "2020-01-01T00:00:00.000Z"},
    )
    assert response.status_code == 400
    assert "不能早于" in response.json()["message"]


def test_list_records_with_pagination_and_filters(client, auth_token):
    """获取记录列表（分页、筛选）"""
    client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京W12345"},
    )
    response = client.get(
        "/api/v1/records?page=1&pageSize=10",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    body = response.json()
    assert response.status_code == 200
    assert body["data"]["page"] == 1
    assert body["data"]["pageSize"] == 10
    assert body["data"]["total"] >= 1


def test_list_records_filter_by_status(client, auth_token):
    """按状态筛选"""
    create = client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京X12345"},
    )
    record_id = create.json()["data"]["id"]

    # Filter by 'in'
    response = client.get(
        "/api/v1/records?status=in",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 200
    for item in response.json()["data"]["list"]:
        assert item["status"] == "in"

    # Exit the record
    client.put(
        f"/api/v1/records/{record_id}/exit",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={},
    )

    # Filter by 'out'
    response = client.get(
        "/api/v1/records?status=out",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 200
    for item in response.json()["data"]["list"]:
        assert item["status"] == "out"


def test_list_records_search_and_sort(client, auth_token):
    """按车牌号搜索 / 按日期范围 / 排序"""
    client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京Y12345"},
    )

    # Search by plateNumber
    resp = client.get(
        "/api/v1/records?plateNumber=京Y12345",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["total"] >= 1

    # Sort ascending
    resp = client.get(
        "/api/v1/records?sortBy=entry_time&sortOrder=asc",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert resp.status_code == 200


def test_export_csv_success(client, auth_token):
    """导出CSV成功（含BOM头、Content-Type）"""
    response = client.get(
        "/api/v1/records/export",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    # Check BOM header
    content = response.text
    assert content.startswith("\ufeff")
    assert "序号" in content
    assert "车牌号" in content
    assert "Content-Disposition" in response.headers


def test_export_csv_with_date_range(client, auth_token):
    """带日期范围导出"""
    response = client.get(
        "/api/v1/records/export?startDate=2026-01-01&endDate=2026-12-31",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]


def test_check_in_status(client, auth_token):
    """检查在场状态"""
    # No active record
    resp = client.get(
        "/api/v1/records/check-in?plateNumber=京A00001",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["hasActiveRecord"] is False

    # Create a record
    client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"plateNumber": "京A00001"},
    )

    # Now has active record
    resp = client.get(
        "/api/v1/records/check-in?plateNumber=京A00001",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["hasActiveRecord"] is True
    assert resp.json()["data"]["record"]["plateNumber"] == "京A00001"
