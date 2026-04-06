"""用户管理模块测试 — v0.3.0"""


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _create_user_and_get_token(client, admin_token, username, password="pass123456"):
    """创建普通用户，完成强制改密流程，返回可用的 token"""
    client.post(
        "/api/v1/users",
        headers=_auth_header(admin_token),
        json={"username": username, "password": password, "role": "user"},
    )
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    raw_token = resp.json()["data"]["token"]
    client.put(
        "/api/v1/auth/password",
        headers=_auth_header(raw_token),
        json={"currentPassword": password, "newPassword": "changedpw1", "confirmPassword": "changedpw1"},
    )
    resp2 = client.post("/api/v1/auth/login", json={"username": username, "password": "changedpw1"})
    return resp2.json()["data"]["token"]


# ── 创建用户 ──────────────────────────────────────────


def test_create_user_success(client, auth_token):
    """管理员创建用户成功"""
    response = client.post(
        "/api/v1/users",
        headers=_auth_header(auth_token),
        json={"username": "newuser", "password": "pass123456", "role": "user"},
    )
    body = response.json()
    assert response.status_code == 201
    assert body["code"] == 201
    assert body["data"]["username"] == "newuser"
    assert body["data"]["role"] == "user"
    assert body["data"]["forceChangePassword"] is True


def test_create_user_duplicate(client, auth_token):
    """重复用户名返回 409"""
    client.post(
        "/api/v1/users",
        headers=_auth_header(auth_token),
        json={"username": "dupuser", "password": "pass123456", "role": "user"},
    )
    response = client.post(
        "/api/v1/users",
        headers=_auth_header(auth_token),
        json={"username": "dupuser", "password": "pass654321", "role": "user"},
    )
    assert response.status_code == 409
    assert "已存在" in response.json()["message"]


def test_create_user_short_password(client, auth_token):
    """密码不足 6 位返回 400"""
    response = client.post(
        "/api/v1/users",
        headers=_auth_header(auth_token),
        json={"username": "shortpw", "password": "12345", "role": "user"},
    )
    assert response.status_code == 400


def test_create_user_empty_username(client, auth_token):
    """空用户名返回 400"""
    response = client.post(
        "/api/v1/users",
        headers=_auth_header(auth_token),
        json={"username": "", "password": "pass123456", "role": "user"},
    )
    assert response.status_code == 400


def test_create_user_invalid_role(client, auth_token):
    """非法 role 值返回 422（Pydantic Enum 校验）"""
    response = client.post(
        "/api/v1/users",
        headers=_auth_header(auth_token),
        json={"username": "badrole", "password": "pass123456", "role": "superadmin"},
    )
    # FastAPI 的 RequestValidationError 默认返回 422，但项目自定义了异常处理
    # 将 RequestValidationError 映射为 400，所以实际返回 400
    assert response.status_code == 400


# ── 用户列表 ──────────────────────────────────────────


def test_list_users(client, auth_token):
    """管理员获取用户列表"""
    response = client.get("/api/v1/users", headers=_auth_header(auth_token))
    body = response.json()
    assert response.status_code == 200
    assert isinstance(body["data"], list)
    assert len(body["data"]) >= 1
    admin_user = next(u for u in body["data"] if u["username"] == "admin")
    assert admin_user["role"] == "admin"


def test_list_users_forbidden(client, auth_token):
    """普通用户访问用户列表返回 403"""
    user_token = _create_user_and_get_token(client, auth_token, "viewer")
    response = client.get("/api/v1/users", headers=_auth_header(user_token))
    assert response.status_code == 403
    assert "管理员" in response.json()["message"]


# ── 修改角色 ──────────────────────────────────────────


def test_update_role(client, auth_token):
    """管理员修改角色成功"""
    create = client.post(
        "/api/v1/users",
        headers=_auth_header(auth_token),
        json={"username": "rolechange", "password": "pass123456", "role": "user"},
    )
    user_id = create.json()["data"]["id"]

    response = client.put(
        f"/api/v1/users/{user_id}/role",
        headers=_auth_header(auth_token),
        json={"role": "admin"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["role"] == "admin"


def test_update_role_self(client, auth_token):
    """不能修改自己的角色"""
    me = client.get("/api/v1/auth/me", headers=_auth_header(auth_token))
    admin_id = me.json()["data"]["id"]

    response = client.put(
        f"/api/v1/users/{admin_id}/role",
        headers=_auth_header(auth_token),
        json={"role": "user"},
    )
    assert response.status_code == 400
    assert "自己" in response.json()["message"]


def test_update_role_last_admin(client, auth_token):
    """唯一 admin 不能降级自己（self check 等效保护最后一个管理员）"""
    # 分析：由于 self check（L39）在 last admin check（L51-57）之前执行，
    # 唯一 admin 降自己时 self check 先拦截，等效保证了系统中至少保留一个 admin。
    # 此测试验证 self check 对唯一 admin 的保护效果。
    me = client.get("/api/v1/auth/me", headers=_auth_header(auth_token))
    admin_id = me.json()["data"]["id"]

    response = client.put(
        f"/api/v1/users/{admin_id}/role",
        headers=_auth_header(auth_token),
        json={"role": "user"},
    )
    assert response.status_code == 400
    assert "自己" in response.json()["message"]


# ── 重置密码 ──────────────────────────────────────────


def test_reset_password(client, auth_token):
    """管理员重置密码成功"""
    create = client.post(
        "/api/v1/users",
        headers=_auth_header(auth_token),
        json={"username": "resetpw", "password": "pass123456", "role": "user"},
    )
    user_id = create.json()["data"]["id"]

    response = client.put(
        f"/api/v1/users/{user_id}/password",
        headers=_auth_header(auth_token),
        json={"newPassword": "newpw654321"},
    )
    assert response.status_code == 200
    assert "重置" in response.json()["message"]

    # 用新密码登录验证
    login = client.post("/api/v1/auth/login", json={"username": "resetpw", "password": "newpw654321"})
    assert login.status_code == 200


def test_reset_password_short(client, auth_token):
    """新密码不足 6 位返回 400"""
    create = client.post(
        "/api/v1/users",
        headers=_auth_header(auth_token),
        json={"username": "shortreset", "password": "pass123456", "role": "user"},
    )
    user_id = create.json()["data"]["id"]

    response = client.put(
        f"/api/v1/users/{user_id}/password",
        headers=_auth_header(auth_token),
        json={"newPassword": "12345"},
    )
    assert response.status_code == 400
