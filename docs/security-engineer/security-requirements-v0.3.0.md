# 车牌管理系统 - 安全需求清单 v0.3.0

**版本**: 0.3.0
**日期**: 2026-04-05
**作者**: 小虾米（安全工程师）
**基于**: v0.3.0 架构文档 + API 规范 + 源码审查

---

## 变更摘要（v0.1.0 -> v0.3.0）

| 变更项 | 安全影响 |
|--------|----------|
| admin 表扩展为 users 表，新增 role 字段 | 新增角色鉴权攻击面：角色伪造、权限提升 |
| JWT token 包含 role 字段 | token 泄露后可直接获知并利用角色权限 |
| 新增用户管理 CRUD 接口（仅管理员） | 新增 4 个高风险接口：注册、列表、改角色、重置密码 |
| 管理员可重置任意用户密码 | 密码重置无二次确认，Token 泄露即全账户沦陷 |
| 取消分页，全量返回车牌数据 | 大数据量下内存溢出风险；数据批量泄露风险 |
| 新增手机号 11 位校验 | 输入校验改善，但需前后端同步 |
| 从 SQLite 迁移到 PostgreSQL | 数据文件直接下载风险消除，但新增连接串泄露风险 |
| 从 Node.js 迁移到 Python FastAPI | 技术栈安全基线需重新评估 |

---

## 1. 系统安全边界

### 1.1 外部入口

| 入口 | 类型 | 风险说明 |
|------|------|----------|
| `POST /api/v1/auth/login` | 无鉴权接口 | 暴力破解切入点，v0.3.0 多用户场景下攻击面扩大 |
| `GET /api/v1/*`（业务接口） | JWT 鉴权 | Token 泄露可访问对应角色的所有数据 |
| `POST/PUT /api/v1/users/*` | 管理员鉴权 | 仅 admin 角色可访问，但角色校验依赖 JWT 中的 role 字段 |
| `GET /api/v1/plates` | 用户鉴权（全量返回） | 取消分页后，单次请求可获取全部车牌+业主数据 |
| Nginx :80 | HTTP 入口 | 未强制 HTTPS 时存在中间人攻击风险 |
| PostgreSQL :5432 | 数据库端口 | Docker 内网，但若网络配置错误则直接暴露 |

### 1.2 敏感数据资产

| 数据 | 存储位置 | 敏感级别 | v0.3.0 变化 |
|------|----------|----------|-------------|
| 用户密码哈希 | users.password_hash | 高 | 多用户场景，每个用户密码都是攻击目标 |
| JWT Secret | 环境变量 JWT_SECRET | 极高 | 泄露可伪造任意用户+任意角色的 Token |
| 用户角色 | users.role + JWT payload | 高 | 角色字段同时存在于 DB 和 Token 中，任一被篡改可提权 |
| 业主姓名 | plate.owner_name | 中 | 全量返回接口使批量获取更容易 |
| 联系电话 | plate.phone | 中 | PII，全量返回时可批量导出 |
| 车位号 | plate.parking_spot | 中 | 新增字段，关联物理位置信息 |
| 车牌号 | plate.plate_number / record.plate_number | 中 | 车辆轨迹信息 |
| 收费金额 | record.fee | 低 | 业务数据 |
| 系统配置 | setting.* | 低 | 收费标准被篡改直接影响计费 |
| DATABASE_URL | 环境变量 | 极高 | 包含数据库账号密码，泄露即全库数据暴露 |

### 1.3 信任边界划分

```
[互联网] --HTTP--> [Nginx:80] --proxy--> [FastAPI:3000] --SQL--> [PostgreSQL:5432]
                     |                      |                         |
                   边界1                  边界2                     边界3
                (HTTPS终止)          (JWT+角色鉴权)            (连接串+网络隔离)
```

- **边界 1**：互联网到 Nginx，MVP 阶段可能无 HTTPS，JWT Token 明文传输
- **边界 2**：Nginx 到 FastAPI，JWT 鉴权 + 角色校验，当前 role 校验逻辑是关键防线
- **边界 3**：FastAPI 到 PostgreSQL，DATABASE_URL 泄露风险；Docker 内网默认可信

---

## 2. STRIDE 威胁分析

### S -- Spoofing（身份伪造）

| 编号 | 攻击场景 | 影响范围 | 风险等级 | 对应接口/模块 |
|------|----------|----------|----------|---------------|
| S-01 | 暴力破解任意用户密码，多用户场景下攻击面从 1 个账户扩展到 N 个 | 任意账户沦陷 | 高 | `POST /auth/login` |
| S-02 | JWT Secret 泄露或过短，攻击者伪造含 role=admin 的 Token | 系统完全失控 | 高 | `core/security.py` |
| S-03 | 窃取他人 JWT Token（XSS 或网络嗅探），冒充该用户 | 数据泄露/篡改 | 高 | 所有业务接口 |
| S-04 | 管理员重置用户密码接口被利用（Token 泄露后），重置任意用户密码并登录 | 全账户接管 | 高 | `PUT /users/:id/password` |
| S-05 | 默认密码 `admin123` 未修改，admin 初始账户直接可登录 | 系统完全失控 | 高 | `init_db.py` 种子数据 |
| S-06 | 新创建用户使用弱密码（如 6 位纯数字），被暴力破解 | 单账户沦陷 | 中 | `POST /users` |

### T -- Tampering（数据篡改）

| 编号 | 攻击场景 | 影响范围 | 风险等级 | 对应接口/模块 |
|------|----------|----------|----------|---------------|
| T-01 | SQL 注入：车牌搜索、记录筛选参数拼接 SQL | 数据泄露/删除/提权 | 中 | 车牌搜索、记录查询（SQLAlchemy ORM 已缓解，但 LIKE 查询仍需关注） |
| T-02 | 篡改用户角色：admin 修改其他用户角色为 admin 或降级最后一个 admin | 权限体系崩溃 | 高 | `PUT /users/:id/role` |
| T-03 | 篡改收费配置（totalSpots、费率），造成计费异常 | 经济损失 | 中 | `PUT /settings` |
| T-04 | 伪造出场时间（exitTime 早于 entryTime），导致计费异常 | 计费逻辑绕过 | 中 | `PUT /records/:id/exit` |
| T-05 | 中间人篡改 API 响应（无 HTTPS 时） | 前端展示伪造数据 | 中 | 所有接口 |
| T-06 | JWT payload 中 role 字段被客户端篡改（若签名算法存在弱点） | 权限提升 | 高 | JWT 中间件 |
| T-07 | settings 接口更新使用 `dict = Body(...)` 无 Schema 校验，任意字段可注入 | 数据污染 | 中 | `PUT /settings` |

### R -- Repudiation（抵赖）

| 编号 | 攻击场景 | 影响范围 | 风险等级 | 对应接口/模块 |
|------|----------|----------|----------|---------------|
| R-01 | 管理员否认修改过用户角色 | 无法追溯权限变更 | 中 | `PUT /users/:id/role` |
| R-02 | 管理员否认重置过某用户密码 | 账户操作不可追溯 | 中 | `PUT /users/:id/password` |
| R-03 | 管理员否认修改过收费配置 | 无法追溯责任 | 低 | `PUT /settings` |
| R-04 | 任意用户否认删除过车牌记录 | 数据丢失无法追责 | 低 | `DELETE /plates/:id` |
| R-05 | 多用户场景下，无法确认某操作具体由哪个用户执行 | 责任不清 | 中 | 全局（无操作审计） |

### I -- Information Disclosure（信息泄露）

| 编号 | 攻击场景 | 影响范围 | 风险等级 | 对应接口/模块 |
|------|----------|----------|----------|---------------|
| I-01 | JWT Payload 中包含 id + username + role，Base64 可直接解码 | 用户信息泄露 | 中 | JWT Token |
| I-02 | GET /plates 全量返回，包含所有业主姓名、手机号、车牌号 | PII 批量泄露 | 高 | `GET /plates` |
| I-03 | GET /users 返回所有用户信息（含角色），管理员 Token 泄露后用户体系暴露 | 用户信息批量泄露 | 高 | `GET /users` |
| I-04 | 导出 CSV 接口被滥用，批量下载业主信息+车辆进出记录 | 全量业务数据泄露 | 中 | `GET /records/export` |
| I-05 | 错误响应泄露栈信息或 SQL 语句 | 辅助后续攻击 | 中 | 全局错误处理 |
| I-06 | 无 HTTPS，网络嗅探获取 JWT Token | Token 泄露 | 中 | 所有接口 |
| I-07 | DATABASE_URL 环境变量泄露（日志、错误信息） | 数据库完全暴露 | 高 | `core/config.py` |
| I-08 | Python/FastAPI/uvicorn 版本号暴露 | 辅助漏洞利用 | 低 | HTTP 响应头 |

### D -- Denial of Service（拒绝服务）

| 编号 | 攻击场景 | 影响范围 | 风险等级 | 对应接口/模块 |
|------|----------|----------|----------|---------------|
| D-01 | 登录接口暴力请求，消耗服务器资源 | 服务不可用 | 中 | `POST /auth/login` |
| D-02 | 取消分页后，车牌数据量增长到万级时，单次查询加载全部数据导致内存溢出 | 服务崩溃 | 中 | `GET /plates` |
| D-03 | 导出接口请求超大时间范围，内存中组装大量 CSV 数据 | 内存耗尽 | 中 | `GET /records/export` |
| D-04 | 登录限流使用内存字典存储，大量不同用户名攻击可耗尽内存 | 内存溢出 | 低 | `login_limiter.py` |
| D-05 | 车牌搜索接口高频调用（自动补全场景） | 数据库 IO 打满 | 低 | `GET /plates/search` |
| D-06 | POST /users 管理员接口被高频调用创建大量用户 | 数据膨胀 | 低 | `POST /users` |

### E -- Elevation of Privilege（权限提升）

| 编号 | 攻击场景 | 影响范围 | 风险等级 | 对应接口/模块 |
|------|----------|----------|----------|---------------|
| E-01 | 普通用户伪造 JWT Token 中的 role 字段为 admin（需 JWT Secret 泄露配合） | 系统完全失控 | 高 | JWT 中间件 |
| E-02 | 管理员把自己的角色降级为 user 后，系统无管理员 | 管理功能不可用 | 中 | `PUT /users/:id/role` |
| E-03 | 当前代码中 `require_password_changed` 仍查询 Admin 模型而非 User 模型，鉴权可能失效 | 鉴权绕过 | 高 | `dependencies/auth.py` |
| E-04 | 车牌管理接口（增删改）所有登录用户均可操作，无操作者记录，普通用户可删除任意车牌 | 数据丢失 | 中 | `DELETE /plates/:id` |
| E-05 | 用户管理接口（`/users/*`）无 require_admin 依赖注入（当前源码中 router.py 未注册 users 模块） | 普通用户可能直接访问用户管理接口 | 高 | `api/router.py` |
| E-06 | settings 接口仅依赖 require_password_changed，无 admin 角色校验 | 普通用户可修改系统设置 | 高 | `api/settings.py` |

---

## 3. 高风险接口清单

以下接口在 v0.3.0 中需重点防护：

| 优先级 | 接口 | 风险点 | 防护重点 |
|--------|------|--------|----------|
| **P0** | `POST /auth/login` | 多用户暴力破解 | IP 级别限流 + 用户名级别锁定 + 登录日志 |
| **P0** | `PUT /users/:id/role` | 角色篡改 | 防止自降级 + 保留最后 admin + 操作审计 |
| **P0** | `PUT /users/:id/password` | 任意用户密码重置 | 操作审计 + 重置后强制改密（已设计） |
| **P0** | `POST /users` | 弱密码用户创建 | 密码强度校验 + 默认强制改密 |
| **P0** | 所有 `/users/*` 接口 | 缺少 admin 角色鉴权 | 必须添加 require_admin 依赖 |
| **P0** | `GET /settings` / `PUT /settings` | 缺少 admin 角色鉴权 | 必须添加 require_admin 依赖 |
| **P0** | `GET /plates` | 全量 PII 数据暴露 | 评估数据量上限 + 导出行为审计 |
| **P1** | `GET /records/export` | 批量数据导出 | 导出频率限制 + 时间范围限制 |
| **P1** | `PUT /settings` | 配置篡改 | Pydantic Schema 校验 + 操作日志 |
| **P1** | `PUT /records/:id/exit` | 计费逻辑绕过 | exitTime >= entryTime 服务端校验 |
| **P2** | `GET /stats/*` | 轮询放大 | 响应缓存 |
| **P2** | `POST /plates` / `PUT /plates/:id` | 手机号校验绕过 | 前后端同步正则校验 |

---

## 4. 数据敏感点分析

### 4.1 核心敏感数据

| 数据字段 | 当前存储方式 | 风险评估 | 建议 |
|----------|-------------|----------|------|
| password_hash | pbkdf2_sha256, 600000 迭代 | 安全 | 保持当前方案 |
| JWT_SECRET | 环境变量，默认空字符串 | **极高风险** | 默认值必须移除或强制校验非空 |
| role (DB) | VARCHAR(16), 明文 | 低风险 | DB 内存储，攻击者需先获取 DB 访问 |
| role (JWT) | Token payload, Base64 可读 | 中风险 | 不可加密（无状态鉴权需要），依赖签名防篡改 |
| phone | VARCHAR(32), 明文 | 中风险 | 全量返回时批量暴露，建议列表接口脱敏 |
| owner_name | VARCHAR(128), 明文 | 中风险 | 同上 |
| plate_number | VARCHAR(32), 明文 | 中风险 | 业务必需 |
| parking_spot | VARCHAR(32), 明文 | 低风险 | 物理位置信息 |
| DATABASE_URL | 环境变量，含明文密码 | 高风险 | 泄露即数据库完全暴露 |

### 4.2 JWT Token 敏感性分析

v0.3.0 JWT Payload 结构：`{id, username, role, exp}`

- `id` + `username`：可直接读出用户身份
- `role`：可直接读出权限级别，攻击者可精确选择攻击目标
- 前端存储于 `localStorage`：XSS 攻击可窃取

---

## 5. 安全加固要求

### P0 -- 必须实现（不实现则不建议上线）

#### 5.1 认证与鉴权

- [ ] **JWT Secret 强制校验**：JWT_SECRET 为空时服务启动失败（拒绝空字符串默认值），必须使用 >= 32 字节加密安全随机字符串
  ```python
  # core/config.py 启动时校验
  if not settings.jwt_secret:
      raise RuntimeError("JWT_SECRET environment variable is required")
  ```

- [ ] **JWT Token 结构安全**：Payload 包含 `{id, username, role, exp}`，禁止包含密码哈希；设置 `exp` 不超过 24 小时

- [ ] **角色鉴权中间件**：实现 `require_admin` 和 `require_user` 两个依赖注入函数，基于 JWT 中的 `role` 字段校验
  ```python
  # dependencies/auth.py
  def require_admin(user: dict = Depends(require_password_changed)) -> dict:
      if user.get("role") != "admin":
          raise APIError(403, "需要管理员权限")
      return user

  def require_user(user: dict = Depends(require_password_changed)) -> dict:
      if user.get("role") not in ("admin", "user"):
          raise APIError(403, "无权限访问")
      return user
  ```

- [ ] **用户管理接口必须添加 require_admin**：`POST /users`、`GET /users`、`PUT /users/:id/role`、`PUT /users/:id/password` 四个接口路由级别添加 `dependencies=[Depends(require_admin)]`

- [ ] **系统设置接口必须添加 require_admin**：`GET /settings`、`PUT /settings` 路由级别添加 `dependencies=[Depends(require_admin)]`

- [ ] **数据模型迁移**：`dependencies/auth.py` 中的 `require_password_changed` 函数必须查询 `User` 模型（而非当前的 `Admin` 模型），否则多用户鉴权失效

- [ ] **Token 中的 role 与数据库 role 一致性**：鉴权时直接信任 JWT 中的 role（无状态方案），但修改角色后旧 Token 中的 role 仍为旧值。需确认业务容忍度，或引入 Token 失效机制

- [ ] **强制改密逻辑**：`forceChangePassword=true` 时，仅放行 `PUT /auth/password` 和 `GET /auth/me`，其他接口返回 403

- [ ] **密码强度要求**：最少 6 位（已有），v0.3.0 建议增加复杂度要求：必须包含字母和数字

- [ ] **密码存储**：pbkdf2_sha256, 600000 迭代（当前已实现，保持）

#### 5.2 输入校验

- [ ] **手机号 11 位校验**：后端 Pydantic Schema 使用正则 `^1[3-9]\d{9}$`，前端同步校验
  ```python
  # schemas/plates.py
  from pydantic import field_validator
  import re

  class PlatePayload(BaseModel):
      phone: str | None = None

      @field_validator('phone')
      @classmethod
      def validate_phone(cls, v):
          if v and not re.match(r'^1[3-9]\d{9}$', v):
              raise ValueError('手机号格式不正确，须为11位')
          return v
  ```

- [ ] **车牌号格式校验**：服务端正则校验（已有 PLATE_REGEX），保持

- [ ] **车牌管理 Schema 更新**：`PlatePayload` 需移除 `vehicleType` 和 `monthlyStart`，新增 `parkingSpot`

- [ ] **用户注册输入校验**：Pydantic Schema 校验 username（2-64字符）、password（>=6位）、role（枚举值 admin/user）

- [ ] **角色修改输入校验**：role 值必须为 `admin` 或 `user`，使用 Pydantic 枚举校验

- [ ] **系统设置更新校验**：`PUT /settings` 接口当前使用 `dict = Body(...)`，必须改为 Pydantic Schema 校验，仅允许已知 key 和合法 value

- [ ] **全量查询数据量保护**：GET /plates 虽取消分页，但后端应设置最大返回条数上限（如 5000），超出时返回错误提示需引入分页

- [ ] **排序参数白名单**：sortBy 仅允许 `parking_spot` / `monthly_end`，sortOrder 仅允许 `asc` / `desc`

- [ ] **请求体大小限制**：FastAPI 默认无限制，需配置中间件限制请求体大小
  ```python
  # main.py
  from fastapi import Request
  from fastapi.middleware import Middleware

  @app.middleware("http")
  async def limit_request_size(request: Request, call_next):
      if request.headers.get("content-length"):
          if int(request.headers["content-length"]) > 1_000_000:  # 1MB
              return JSONResponse(status_code=413, content={"code": 413, "message": "请求体过大"})
      return await call_next(request)
  ```

#### 5.3 接口安全

- [ ] **登录频率限制**：同一 IP 每分钟最多 10 次请求；同一用户名连续失败 5 次后锁定 15 分钟（当前 login_limiter.py 已实现用户名级锁定，需补充 IP 级限制）

- [ ] **全局速率限制**：所有 API 接口每 IP 每分钟最多 120 次请求

- [ ] **安全响应头**：FastAPI 中添加安全头中间件
  ```python
  @app.middleware("http")
  async def add_security_headers(request, call_next):
      response = await call_next(request)
      response.headers["X-Content-Type-Options"] = "nosniff"
      response.headers["X-Frame-Options"] = "DENY"
      response.headers["X-XSS-Protection"] = "0"
      response.headers["Cache-Control"] = "no-store"
      response.headers["Pragma"] = "no-cache"
      return response
  ```

- [ ] **CORS 配置**：生产环境仅允许同域请求；开发环境仅允许 `http://localhost:5173`（当前 main.py 已实现，保持）

- [ ] **角色修改保护**：
  - 不允许修改自己的角色（防自降级）
  - 至少保留一个 admin 角色用户（最后一个 admin 不能被降级）
  ```python
  def update_role(db, target_user_id, current_user_id, new_role):
      if target_user_id == current_user_id:
          raise APIError(403, "不能修改自己的角色")
      if new_role == "user":
          admin_count = db.execute(
              select(func.count()).select_from(User).where(User.role == "admin")
          ).scalar_one()
          target = db.get(User, target_user_id)
          if target and target.role == "admin" and admin_count <= 1:
              raise APIError(403, "至少保留一个管理员账户")
  ```

#### 5.4 错误处理

- [ ] **全局错误处理**：捕获所有未处理异常，返回统一错误响应，不泄露栈信息、SQL 语句、文件路径

- [ ] **JWT 错误信息统一**：Token 无效/过期/签名错误统一返回 401，不区分具体原因（当前 `decode_token` 已实现）

- [ ] **隐藏版本信息**：uvicorn 启动参数禁用 `--version` 输出；Nginx 配置 `server_tokens off`

### P1 -- 建议实现（显著提升安全性）

#### 5.5 Token 安全增强

- [ ] **前端 Token 存储改进**：优先使用 Pinia store（内存）+ sessionStorage 存储 Token，替换 localStorage（XSS 可读取）

- [ ] **密码修改后 Token 失效**：记录密码最后修改时间，鉴权时对比 Token 的 `iat` 与密码更新时间，早于更新时间的 Token 视为无效
  ```python
  # 鉴权时校验
  admin = db.get(User, user["id"])
  if admin and admin.updated_at > datetime.fromtimestamp(user.get("iat", 0), tz=UTC):
      raise APIError(401, "密码已修改，请重新登录")
  ```

- [ ] **角色修改后 Token 失效**：同上逻辑，角色变更后旧 Token 应失效

#### 5.6 数据安全

- [ ] **手机号脱敏**：列表接口中 phone 字段返回脱敏值（如 `138****8000`），详情接口返回完整值
  ```python
  def mask_phone(phone: str | None) -> str | None:
      if phone and len(phone) == 11:
          return f"{phone[:3]}****{phone[7:]}"
      return phone
  ```

- [ ] **导出接口防护**：导出操作记录审计日志；限制单次导出时间范围不超过 365 天；限制导出频率（每分钟 1 次）

- [ ] **DATABASE_URL 保护**：日志中禁止打印 DATABASE_URL；错误信息中禁止包含连接串

#### 5.7 审计日志

- [ ] **关键操作记录**（v0.3.0 扩展）：

  | 操作 | 日志级别 | 记录内容 |
  |------|----------|----------|
  | 登录成功 | INFO | username, IP, role |
  | 登录失败 | WARN | username, IP |
  | 创建用户 | INFO | operator, target_username, role |
  | 修改角色 | WARN | operator, target_user, old_role, new_role |
  | 重置密码 | WARN | operator, target_user |
  | 修改系统设置 | WARN | operator, changed_keys |
  | 删除车牌 | WARN | operator, plate_id, plate_number |
  | 导出记录 | INFO | operator, date_range, record_count |

- [ ] **日志存储**：写入文件 `logs/audit.log`，格式为 JSON Lines，按日轮转

- [ ] **日志内容安全**：日志中禁止记录密码明文、Token 值、数据库连接串

### P2 -- 后续跟进（v0.3.0 之后迭代）

- [ ] **HTTPS 强制**：生产环境配置 SSL 证书，Nginx 开启 HTTPS 并 301 重定向 HTTP
- [ ] **CSP 策略**：配置 Content-Security-Policy，限制脚本来源
- [ ] **phone/owner_name 加密存储**：使用 AES-256 加密敏感 PII 字段
- [ ] **Token 刷新机制**：引入 refresh token，缩短 access token 有效期至 15 分钟
- [ ] **登录日志可查看**：管理后台可查看最近登录记录
- [ ] **双因素认证**：管理员登录增加验证码或 TOTP
- [ ] **车牌操作权限细分**：普通用户仅可新增车牌，删除和修改需管理员审批
- [ ] **PostgreSQL 连接加密**：配置 SSL 模式连接数据库

---

## 6. 源码层面已识别的关键问题

> 以下问题基于 v0.3.0 开发前（当前 main 分支）源码审查发现，需要在开发阶段重点修复。

| 编号 | 问题 | 文件位置 | 风险等级 | 说明 |
|------|------|----------|----------|------|
| CODE-01 | `require_password_changed` 仍查询 `Admin` 模型 | `dependencies/auth.py:25` | **高** | v0.3.0 需改为查询 `User` 模型并检查 `role` 字段 |
| CODE-02 | `auth_service.login` 未在 token 中包含 `role` | `services/auth_service.py:23` | **高** | v0.3.0 token 需包含 `role` 字段 |
| CODE-03 | `auth_service.login` 未返回 `role` 字段 | `services/auth_service.py:24` | **高** | v0.3.0 login 响应需包含 `role` |
| CODE-04 | `auth_service.get_me` 未返回 `role` 字段 | `services/auth_service.py:31` | **高** | v0.3.0 me 响应需包含 `role` |
| CODE-05 | `plates_service` 仍使用 `vehicle_type` 和 `monthly_start` | `services/plates_service.py` 全文 | **高** | v0.3.0 需移除旧字段、新增 `parking_spot` |
| CODE-06 | `PlatePayload` Schema 缺少 `parkingSpot`、仍含 `vehicleType` | `schemas/plates.py` | **高** | v0.3.0 需更新 Schema |
| CODE-07 | `plates.py` API 仍使用分页参数 | `api/plates.py:26-31` | **中** | v0.3.0 取消分页，需改为全量查询+排序 |
| CODE-08 | `settings.py` 无 admin 角色校验 | `api/settings.py:11` | **高** | v0.3.0 需添加 `require_admin` 依赖 |
| CODE-09 | `settings.py` 更新使用裸 `dict` 接收 | `api/settings.py:20` | **中** | 需改为 Pydantic Schema 校验 |
| CODE-10 | `router.py` 未注册 users 模块 | `api/router.py` | **高** | v0.3.0 需新增 users 路由注册 |
| CODE-11 | `init_db.py` 种子数据使用 `Admin` 模型 | `db/init_db.py` | **高** | v0.3.0 需改为 `User` 模型 |
| CODE-12 | `config.py` JWT_SECRET 默认空字符串 | `core/config.py:69` | **高** | 必须在启动时校验非空 |
| CODE-13 | `login_limiter.py` 仅基于用户名限流，无 IP 级别限制 | `middleware/login_limiter.py` | **中** | 需补充 IP 级别限流 |
| CODE-14 | `models/admin.py` 仍为 Admin 模型，无 role 字段 | `models/admin.py` | **高** | v0.3.0 需新增 User 模型 |
| CODE-15 | 前端路由守卫仅检查 token 存在性，不校验角色 | `router/index.js:49-57` | **中** | v0.3.0 需添加角色路由守卫 |
| CODE-16 | 前端 Token 存储于 localStorage | `composables/useAuth.js:19` | **中** | XSS 可读取，建议改为 sessionStorage |

---

## 7. 安全编码检查清单（v0.3.0）

### 后端工程师检查清单

| # | 检查项 | 验证方式 | 优先级 |
|---|--------|----------|--------|
| 1 | User 模型替代 Admin 模型，包含 role 字段 | 检查 models/user.py | P0 |
| 2 | 所有数据库查询使用 SQLAlchemy ORM（参数化查询），无字符串拼接 SQL | 代码 review | P0 |
| 3 | 用户管理接口（`/users/*`）添加 `require_admin` 依赖 | 检查路由注册 | P0 |
| 4 | 系统设置接口（`/settings/*`）添加 `require_admin` 依赖 | 检查路由注册 | P0 |
| 5 | JWT_SECRET 非空校验，启动时强制检查 | 启动服务测试空值 | P0 |
| 6 | `build_token` 包含 `{id, username, role, exp}` | 解码 Token 验证 | P0 |
| 7 | `require_password_changed` 查询 User 模型 | 检查导入和查询 | P0 |
| 8 | 角色修改保护：禁止自改角色、保留最后 admin | 测试边界场景 | P0 |
| 9 | 手机号正则校验（后端 Pydantic validator） | 传入非法手机号测试 | P0 |
| 10 | 车牌号正则校验保持不变 | 传入非法车牌号测试 | P0 |
| 11 | PlatePayload Schema 更新：移除旧字段，新增 parkingSpot | 检查 schemas/plates.py | P0 |
| 12 | `PUT /settings` 使用 Pydantic Schema 替代 `dict = Body(...)` | 传入非法 key 测试 | P1 |
| 13 | 全量查询设置最大返回条数上限（5000） | 模拟大数据量测试 | P1 |
| 14 | 排序参数白名单校验（sortBy/sortOrder） | 传入非法排序字段测试 | P1 |
| 15 | 请求体大小限制（1MB） | 发送超大请求体测试 | P1 |
| 16 | 登录限流补充 IP 级别限制 | 同 IP 高频请求测试 | P1 |
| 17 | 安全响应头中间件 | 检查响应头 | P1 |
| 18 | 密码修改后旧 Token 失效 | 修改密码后使用旧 Token 请求 | P1 |
| 19 | 关键操作审计日志（角色变更、密码重置、系统设置修改） | 检查日志文件 | P1 |
| 20 | 错误响应不包含栈信息、SQL、文件路径 | 触发 500 检查响应体 | P0 |

### 前端工程师检查清单

| # | 检查项 | 验证方式 | 优先级 |
|---|--------|----------|--------|
| 1 | 登录后存储 role 到 Pinia store + sessionStorage | 检查 useAuth.js | P0 |
| 2 | 路由守卫基于 role 控制页面访问（admin-only 页面拦截） | 直接访问 /users 测试 | P0 |
| 3 | 菜单基于 role 动态渲染（user 不显示用户管理、系统设置） | user 登录后检查菜单 | P0 |
| 4 | 手机号前端 11 位正则校验（与后端一致 `^1[3-9]\d{9}$`） | 输入非法手机号测试 | P0 |
| 5 | 车牌号前端格式校验 | 输入非法车牌号测试 | P0 |
| 6 | Token 存储从 localStorage 改为 sessionStorage | 检查存储代码 | P1 |
| 7 | Axios 拦截器统一处理 401 响应，清除 Token 并跳转登录 | Token 过期后观察行为 | P0 |
| 8 | 403 响应时提示无权限但不暴露系统信息 | 角色不匹配时观察提示 | P0 |
| 9 | 用户输入展示时 Vue 模板自动转义（不使用 v-html） | 检查是否使用 v-html | P0 |
| 10 | 敏感操作（删除车牌、修改角色、重置密码）二次确认弹窗 | 观察操作流程 | P1 |

---

## 8. 环境变量安全要求（v0.3.0 更新）

| 变量 | 要求 | v0.3.0 变化 |
|------|------|-------------|
| `JWT_SECRET` | >= 32 字节随机字符串，**必填**，空值拒绝启动 | 新增强制校验 |
| `JWT_EXPIRES_IN` | <= 24h | 不变 |
| `ADMIN_DEFAULT_PASSWORD` | 首次部署后立即修改；新用户创建时建议随机密码 | 不变 |
| `DATABASE_URL` | 包含 PostgreSQL 密码，日志中禁止打印 | 新增（替代 DB_PATH） |
| `CORS_ORIGIN` | 生产环境仅允许同域 | 不变 |

`.env` 文件必须加入 `.gitignore`，禁止提交到版本控制。

---

## 9. Docker 部署安全要求（v0.3.0 更新）

- [ ] Dockerfile 使用非 root 用户运行 FastAPI
- [ ] PostgreSQL 数据通过 Docker Volume 持久化，不映射到宿主机公开目录
- [ ] 容器间通信使用 Docker 内部网络，PostgreSQL 端口不映射到宿主机
- [ ] 不在镜像中包含 `.env` 文件，通过环境变量注入
- [ ] docker-compose.yml 中 JWT_SECRET 和 DATABASE_URL 设为必填项

---

## 10. 待确认项

- [确认 1]：管理员重置用户密码时，是否需要二次确认机制（如输入管理员自身密码）？建议 P1 阶段实现
- [确认 2]：角色修改后旧 Token 如何处理？选项 A：容忍旧 Token 自然过期（24h 内角色不一致）；选项 B：引入 Token 黑名单或版本号机制。建议 v0.3.0 采用选项 A
- [确认 3]：车牌全量返回的数据量阈值。建议 5000 条为上限，超出时返回错误提示
- [确认 4]：普通用户是否允许删除车牌记录？当前设计允许，建议 v0.3.0 后考虑操作权限细分
- [确认 5]：审计日志是否纳入 v0.3.0 范围？建议至少记录角色变更和密码重置操作
- [确认 6]：DATABASE_URL 中的 PostgreSQL 密码是否使用特殊字符？若包含 `@`、`#` 等字符需 URL 编码
