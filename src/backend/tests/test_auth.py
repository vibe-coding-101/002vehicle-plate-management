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
