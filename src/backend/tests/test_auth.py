def test_login_success(client):
    response = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
    body = response.json()

    assert response.status_code == 200
    assert body["code"] == 200
    assert body["data"]["token"]
    assert body["data"]["expiresIn"] == 86400


def test_login_fail_with_wrong_password(client):
    response = client.post("/api/v1/auth/login", json={"username": "admin", "password": "wrongpassword"})
    assert response.status_code == 401
    assert response.json()["message"] == "用户名或密码错误"


def test_login_fail_with_nonexistent_username(client):
    response = client.post("/api/v1/auth/login", json={"username": "nonexistent", "password": "anypass"})
    assert response.status_code == 401
    assert response.json()["message"] == "用户名或密码错误"


def test_login_fail_with_empty_username(client):
    response = client.post("/api/v1/auth/login", json={"username": "", "password": "admin123"})
    assert response.status_code == 400
    assert "不能为空" in response.json()["message"]


def test_login_fail_with_empty_password(client):
    response = client.post("/api/v1/auth/login", json={"username": "admin", "password": ""})
    assert response.status_code == 400
    assert "不能为空" in response.json()["message"]


def test_get_me_requires_auth(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["message"] == "未认证，请先登录"


def test_change_password(client, auth_token):
    response = client.put(
        "/api/v1/auth/password",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "currentPassword": "admin123",
            "newPassword": "newpass123",
            "confirmPassword": "newpass123",
        },
    )
    assert response.status_code == 200
    assert response.json()["message"] == "密码修改成功"

    relogin = client.post("/api/v1/auth/login", json={"username": "admin", "password": "newpass123"})
    assert relogin.status_code == 200


def test_change_password_then_login_with_new_password(client, auth_token):
    client.put(
        "/api/v1/auth/password",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "currentPassword": "admin123",
            "newPassword": "brandnew654",
            "confirmPassword": "brandnew654",
        },
    )
    relogin = client.post("/api/v1/auth/login", json={"username": "admin", "password": "brandnew654"})
    assert relogin.status_code == 200
    assert relogin.json()["data"]["token"]


def test_change_password_fail_with_wrong_old_password(client, auth_token):
    response = client.put(
        "/api/v1/auth/password",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "currentPassword": "wrongoldpass",
            "newPassword": "newpass123",
            "confirmPassword": "newpass123",
        },
    )
    assert response.status_code == 401
    assert "当前密码错误" in response.json()["message"]


def test_change_password_fail_with_short_new_password(client, auth_token):
    response = client.put(
        "/api/v1/auth/password",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "currentPassword": "admin123",
            "newPassword": "12345",
            "confirmPassword": "12345",
        },
    )
    assert response.status_code == 400
    assert "6" in response.json()["message"]


def test_change_password_fail_with_mismatched_confirm(client, auth_token):
    response = client.put(
        "/api/v1/auth/password",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "currentPassword": "admin123",
            "newPassword": "newpass123",
            "confirmPassword": "different456",
        },
    )
    assert response.status_code == 400
    assert "不一致" in response.json()["message"]


def test_invalid_token_returns_401(client):
    response = client.get("/api/v1/plates", headers={"Authorization": "Bearer invalidtoken12345"})
    assert response.status_code == 401


def test_get_me_success(client, auth_token):
    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {auth_token}"})
    assert response.status_code == 200
    body = response.json()
    assert body["data"]["username"] == "admin"
    assert "id" in body["data"]


# ── v0.3.0 认证变更测试 ──────────────────────────────────


def test_login_returns_role(client):
    """login 返回 role 字段"""
    response = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
    body = response.json()
    assert response.status_code == 200
    assert body["data"]["role"] == "admin"


def test_login_returns_force_change_password(client):
    """login 返回 forceChangePassword 字段"""
    response = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
    body = response.json()
    assert "forceChangePassword" in body["data"]
    assert body["data"]["forceChangePassword"] is False  # admin 默认已改密


def test_me_returns_role(client, auth_token):
    """/auth/me 返回 role 字段"""
    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {auth_token}"})
    assert response.status_code == 200
    body = response.json()
    assert body["data"]["role"] == "admin"
    assert body["data"]["username"] == "admin"


def test_normal_user_login_role(client, auth_token):
    """普通用户登录后 role 为 'user'"""
    # 创建普通用户
    client.post(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"username": "normalguy", "password": "pass123456", "role": "user"},
    )
    resp = client.post("/api/v1/auth/login", json={"username": "normalguy", "password": "pass123456"})
    assert resp.status_code == 200
    assert resp.json()["data"]["role"] == "user"


def test_force_change_password_flow(client, auth_token):
    """新用户首次登录被拦截，改密后才能正常访问"""
    # 创建用户（force_change_password=True）
    client.post(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"username": "forceme", "password": "pass123456", "role": "user"},
    )
    # 首次登录
    login = client.post("/api/v1/auth/login", json={"username": "forceme", "password": "pass123456"})
    assert login.status_code == 200
    assert login.json()["data"]["forceChangePassword"] is True
    token = login.json()["data"]["token"]

    # 未改密时访问其他接口（如 /plates）应返回 403
    plates_resp = client.get("/api/v1/plates", headers={"Authorization": f"Bearer {token}"})
    assert plates_resp.status_code == 403
    assert "修改初始密码" in plates_resp.json()["message"]

    # 改密
    change_resp = client.put(
        "/api/v1/auth/password",
        headers={"Authorization": f"Bearer {token}"},
        json={"currentPassword": "pass123456", "newPassword": "mypass789", "confirmPassword": "mypass789"},
    )
    assert change_resp.status_code == 200

    # 重新登录
    login2 = client.post("/api/v1/auth/login", json={"username": "forceme", "password": "mypass789"})
    assert login2.status_code == 200
    assert login2.json()["data"]["forceChangePassword"] is False
    new_token = login2.json()["data"]["token"]

    # 现在可以正常访问
    plates_resp2 = client.get("/api/v1/plates", headers={"Authorization": f"Bearer {new_token}"})
    assert plates_resp2.status_code == 200
