# 安全审计报告 v0.3.0

**版本**: 0.3.0
**审计日期**: 2026-04-05
**审计人**: 小虾米（安全工程师）
**对照文档**: `docs/security-engineer/security-requirements-v0.3.0.md`

---

## 1. 审计概述

### 1.1 审计范围

**后端代码** (`src/backend/app/`):

| 文件 | 类型 | 说明 |
|------|------|------|
| `app/models/user.py` | 新增 | User 模型，含 role 字段 |
| `app/dependencies/auth.py` | 变更 | 新增 require_admin / require_user |
| `app/api/users.py` | 新增 | 用户管理 CRUD 接口 |
| `app/services/users_service.py` | 新增 | 用户管理业务逻辑 |
| `app/api/plates.py` | 变更 | 取消分页，全量返回 |
| `app/services/plates_service.py` | 变更 | 新增排序白名单、手机号校验 |
| `app/api/settings.py` | 变更 | 添加 require_admin + Pydantic Schema |
| `app/services/settings_service.py` | 变更 | 白名单校验 |
| `app/core/config.py` | 变更 | JWT_SECRET 启动校验 |
| `app/core/security.py` | 变更 | build_token 含 role 字段 |
| `app/schemas/plates.py` | 变更 | 移除旧字段，新增 parkingSpot |
| `app/schemas/users.py` | 新增 | UserRole 枚举 + 输入校验 |
| `app/schemas/settings.py` | 新增 | UpdateSettingsPayload Pydantic Schema |
| `app/db/init_db.py` | 变更 | 使用 User 模型初始化 |
| `app/main.py` | 变更 | 安全头 + 请求体大小限制中间件 |
| `app/api/router.py` | 变更 | 注册 users 路由 |
| `app/core/exceptions.py` | 审查 | 全局错误处理 |
| `app/services/auth_service.py` | 变更 | token 含 role、login 返回 role |
| `app/middleware/login_limiter.py` | 审查 | 用户名级别限流 |

**前端代码** (`src/frontend/src/`):

| 文件 | 类型 | 说明 |
|------|------|------|
| `composables/useAuth.js` | 变更 | sessionStorage 存储 token+role |
| `api/request.js` | 变更 | 401 清除 token、403 提示 |
| `router/index.js` | 变更 | requireAdmin 路由守卫 |
| `views/Layout.vue` | 变更 | 基于 role 的菜单渲染 |
| `views/Plates.vue` | 变更 | 前端手机号校验 |
| `views/Users.vue` | 新增 | 用户管理页面 |
| `views/Account.vue` | 新增 | 账号设置页面 |
| `views/Login.vue` | 变更 | 基于 role 路由跳转 |

### 1.2 审计方法

- 逐文件完整源码审查
- OWASP Top 10 漏洞检测（注入、身份认证缺陷、敏感数据泄露、访问控制缺陷、安全配置错误、XSS）
- 对照 `security-requirements-v0.3.0.md` 第 7 节安全编码检查清单逐项核查
- 验证 v0.3.0 开发前识别的 16 项源码问题（第 6 节 CODE-01 ~ CODE-16）的修复情况

### 1.3 审计结论

**上线建议: 修复 2 项高风险问题后可上线**

v0.3.0 的核心安全架构（JWT 鉴权 + 角色校验 + ORM 参数化查询 + Pydantic 输入校验）整体实现到位。开发前识别的 16 项源码问题中 14 项已修复。剩余 2 项高风险问题（强制改密拦截不完整、无 IP 级别限流）建议在上线前修复。此外还有 6 项中低风险问题建议尽快跟进。

---

## 2. 后端审计结果

### 2.1 逐文件检查清单

#### `app/models/user.py` — User 模型

| 检查项 | 结果 | 说明 |
|--------|------|------|
| User 模型替代 Admin 模型 | 通过 | 包含 id, username, password_hash, role, force_change_password, created_at, updated_at |
| role 字段存在 | 通过 | `String(16), nullable=False, default="user"` |
| password_hash 不含明文 | 通过 | 使用 pbkdf2_sha256 |
| 无敏感数据打印 | 通过 | 模型定义中无 print/log |

#### `app/dependencies/auth.py` — 鉴权中间件

| 检查项 | 结果 | 说明 |
|--------|------|------|
| require_password_changed 查询 User 模型 | 通过 | `from app.models import User`，查询 User 表 |
| require_admin 基于角色校验 | 通过 | 检查 `user.get("role") != "admin"` |
| require_user 基于角色校验 | 通过 | 检查 `role not in ("admin", "user")` |
| Token 解码使用 HS256 算法白名单 | 通过 | `algorithms=["HS256"]` |
| **强制改密拦截范围** | **未通过** | 仅拦截 force_change_password=True 的用户，但允许访问所有非 require_admin/require_user 的接口；`PUT /auth/password` 使用 `get_current_user`（无强制改密检查），导致强制改密用户可以正常访问 `GET /auth/me`（经 require_password_changed）之外的所有非受限接口 |

#### `app/api/users.py` — 用户管理接口

| 检查项 | 结果 | 说明 |
|--------|------|------|
| 路由级别添加 require_admin | 通过 | `dependencies=[Depends(require_admin)]` |
| 路由已注册到 router.py | 通过 | `api_router.include_router(users.router)` |
| update_role 接收 current_user | 通过 | `current_user: dict = Depends(require_admin)` |
| reset_password 密码长度校验 | 通过 | 后端 Pydantic `min_length=6` |

#### `app/services/users_service.py` — 用户管理业务逻辑

| 检查项 | 结果 | 说明 |
|--------|------|------|
| 禁止修改自己角色 | 通过 | `target_user_id == current_user["id"]` 检查 |
| 保留最后一个 admin | 通过 | 降级后检查 admin_count < 1 则回滚 |
| 密码哈希存储 | 通过 | `password_to_hash(password)` |
| 新用户强制改密 | 通过 | `force_change_password=True` |
| 用户名唯一性检查 | 通过 | 查询已有用户名 |
| **admin_count 竞态条件** | **风险** | admin_count 检查与 commit 之间无行锁，高并发下可能两个 admin 同时降级导致无 admin；MVP 阶段可接受 |

#### `app/api/plates.py` — 车牌接口

| 检查项 | 结果 | 说明 |
|--------|------|------|
| 所有接口 require_password_changed | 通过 | 路由级别 `dependencies=[Depends(require_password_changed)]` |
| 无分页参数残留 | 通过 | 全量返回 |
| 无 SQL 注入 | 通过 | 使用 SQLAlchemy ORM 参数化查询 |

#### `app/services/plates_service.py` — 车牌服务

| 检查项 | 结果 | 说明 |
|--------|------|------|
| LIKE 查询使用参数化 | 通过 | `Plate.plate_number.like(f"%{plate_number.strip()}%")` 由 SQLAlchemy ORM 参数化 |
| 排序字段白名单 | 通过 | `allowed_sort_fields = {"parking_spot": ..., "monthly_end": ...}` |
| 手机号正则校验 | 通过 | `PHONE_REGEX = re.compile(r"^1[3-9]\d{9}$")` |
| 车牌号正则校验 | 通过 | `PLATE_REGEX` 校验 |
| search_plates limit 上限 | 通过 | `safe_limit = min(max(int(limit or 10), 1), 20)` |
| **全量查询无条数上限** | **未通过** | list_plates 无 LIMIT，大数据量下存在 DoS 风险 |
| **LIKE 通配符注入** | **风险** | 用户输入含 `%` 或 `_` 时会被 LIKE 当作通配符，可用于信息探测，但风险较低 |

#### `app/api/settings.py` — 系统设置

| 检查项 | 结果 | 说明 |
|--------|------|------|
| require_admin 依赖 | 通过 | `dependencies=[Depends(require_admin)]` |
| Pydantic Schema 校验 | 通过 | 使用 `UpdateSettingsPayload`，仅允许已知字段 |
| 无裸 dict 接收 | 通过 | 已修复 |

#### `app/services/settings_service.py` — 设置服务

| 检查项 | 结果 | 说明 |
|--------|------|------|
| 白名单字段映射 | 通过 | `CAMEL_TO_SNAKE` 限定合法 key |
| 数值类型校验 | 通过 | 检查 isinstance + 正整数/非负等 |
| totalSpots 正整数校验 | 通过 | `int(value) != value or value < 1` |
| freeDurationMinutes 非负校验 | 通过 | `int(value) != value or value < 0` |
| 费率非负校验 | 通过 | `value < 0` 检查 |

#### `app/core/config.py` — 配置

| 检查项 | 结果 | 说明 |
|--------|------|------|
| JWT_SECRET 非空校验 | 通过 | `validate_settings` 中空值抛出 RuntimeError |
| 默认空字符串 | 遗留 | 默认值仍为 `""`，但启动校验会拦截 |
| 默认密码 admin123 | 已知风险 | 仅初始 seed 使用，首次登录不强制改密 admin |

#### `app/core/security.py` — 安全模块

| 检查项 | 结果 | 说明 |
|--------|------|------|
| build_token 包含 role | 通过 | `{**payload, "exp": expires_at}` 传入含 role 的 payload |
| role 默认值 fallback | 通过 | `"role" not in token_payload` 时默认 `"user"` |
| exp 过期时间 | 通过 | 由 JWT_EXPIRES_IN 控制（默认 24h） |
| 密码哈希 600000 迭代 | 通过 | pbkdf2_sha256, 600_000 iterations |
| Token 解码算法白名单 | 通过 | `algorithms=["HS256"]` |
| JWT 错误统一响应 | 通过 | `APIError(401, "认证已过期，请重新登录")`，不区分无效/过期/签名错误 |

#### `app/schemas/plates.py` — 车牌 Schema

| 检查项 | 结果 | 说明 |
|--------|------|------|
| 移除 vehicleType / monthlyStart | 通过 | 仅含 plateNumber, ownerName, phone, parkingSpot, monthlyEnd, remark |
| 新增 parkingSpot | 通过 | `parkingSpot: str | None = None` |
| 手机号 Pydantic validator | 通过 | `@field_validator("phone")` + 正则 `^1[3-9]\d{9}$` |

#### `app/schemas/users.py` — 用户 Schema

| 检查项 | 结果 | 说明 |
|--------|------|------|
| UserRole 枚举校验 | 通过 | `admin` / `user` 两个合法值 |
| username 长度校验 | 通过 | `min_length=2, max_length=64` |
| password 长度校验 | 通过 | `min_length=6` |
| role 默认值 | 通过 | `UserRole.user` |

#### `app/schemas/settings.py` — 设置 Schema

| 检查项 | 结果 | 说明 |
|--------|------|------|
| Pydantic Schema 替代裸 dict | 通过 | 5 个已知字段，类型均为 float |
| 无额外字段注入 | 通过 | Pydantic 默认忽略未知字段 |

#### `app/db/init_db.py` — 数据库初始化

| 检查项 | 结果 | 说明 |
|--------|------|------|
| 使用 User 模型 | 通过 | `from app.models import ... User` |
| admin 默认密码 hash 存储 | 通过 | `password_to_hash(get_settings().admin_default_password)` |
| admin 角色 admin | 通过 | `role="admin"` |
| **admin 不强制改密** | **风险** | `force_change_password=False`，默认密码 admin123 不强制修改 |

#### `app/main.py` — 应用入口

| 检查项 | 结果 | 说明 |
|--------|------|------|
| 安全响应头中间件 | 通过 | X-Content-Type-Options, X-Frame-Options, Cache-Control |
| 请求体大小限制 | 通过 | 1MB 限制，POST/PUT/PATCH 检查 |
| CORS 配置 | 通过 | 由 CORS_ORIGIN 环境变量控制 |
| **缺少 X-XSS-Protection: 0** | **差异** | 安全需求建议设置 `"X-XSS-Protection": "0"`，当前未包含 |
| **缺少 Pragma: no-cache** | **差异** | 安全需求建议设置，当前未包含 |

#### `app/core/exceptions.py` — 全局错误处理

| 检查项 | 结果 | 说明 |
|--------|------|------|
| 500 不泄露栈信息 | 通过 | 返回 `"服务器内部错误"` |
| 不泄露 SQL | 通过 | 通用错误消息 |
| 不泄露文件路径 | 通过 | 通用错误消息 |
| **异常日志 print 到 stdout** | **风险** | `print(f"[Error] {exc}")` 可能泄露异常详情到容器日志，生产环境应使用结构化日志 |

#### `app/services/auth_service.py` — 认证服务

| 检查项 | 结果 | 说明 |
|--------|------|------|
| login 查询 User 模型 | 通过 | `from app.models import User` |
| token 包含 role | 通过 | `build_token({"id": ..., "username": ..., "role": user.role})` |
| login 返回 role | 通过 | `"role": user.role` |
| get_me 返回 role | 通过 | `"role": user.role` |
| 登录限流 | 通过 | 用户名级别 5 次失败锁定 15 分钟 |

#### `app/middleware/login_limiter.py` — 登录限流

| 检查项 | 结果 | 说明 |
|--------|------|------|
| 用户名级别限流 | 通过 | 连续 5 次失败锁定 15 分钟 |
| **无 IP 级别限流** | **未通过** | 攻击者可通过轮换用户名绕过限流 |
| **内存存储无清理** | **风险** | login_attempts 字典持续增长，永不清理（实际使用量有限，风险低） |

#### `app/api/router.py` — 路由注册

| 检查项 | 结果 | 说明 |
|--------|------|------|
| users 路由已注册 | 通过 | `api_router.include_router(users.router)` |

---

## 3. 前端审计结果

### 3.1 逐文件检查清单

#### `composables/useAuth.js` — 认证状态

| 检查项 | 结果 | 说明 |
|--------|------|------|
| sessionStorage 存储 token | 通过 | 已从 localStorage 迁移到 sessionStorage |
| role 存储到 sessionStorage | 通过 | `sessionStorage.setItem('role', role)` |
| 登录后存储 role | 通过 | login 成功后和 fetchMe 后均存储 role |
| 登出清除 token+role | 通过 | `removeItem('token')` + `removeItem('role')` |
| isAdmin 计算属性 | 通过 | `computed(() => getRole() === 'admin')` |

#### `api/request.js` — HTTP 拦截器

| 检查项 | 结果 | 说明 |
|--------|------|------|
| Token 注入 Authorization header | 通过 | `Bearer ${token}` |
| 401 统一处理 | 通过 | 清除 token+role，跳转 /login |
| 403 统一处理 | 通过 | `ElMessage.error('无权限执行此操作')`，不泄露系统信息 |
| 不暴露错误详情 | 通过 | 仅显示通用消息 |

#### `router/index.js` — 路由守卫

| 检查项 | 结果 | 说明 |
|--------|------|------|
| token 存在性检查 | 通过 | `!token` 时跳转 /login |
| requireAdmin 路由守卫 | 通过 | `/users` 页面 `meta: { requireAdmin: true }` |
| 非admin访问admin页面拦截 | 通过 | `to.meta.requireAdmin && role !== 'admin'` 时跳转 /plates |
| 已登录用户访问 /login 重定向 | 通过 | 重定向到对应角色首页 |
| **Settings 页面无 requireAdmin** | **风险** | /settings 页面未设置 `requireAdmin: true`，前端路由守卫不拦截普通用户；但后端 settings 接口已加 require_admin，实际风险低 |

#### `views/Layout.vue` — 菜单渲染

| 检查项 | 结果 | 说明 |
|--------|------|------|
| 基于 role 动态菜单 | 通过 | admin 显示全部菜单，普通用户仅显示 车牌/记录/账号 |
| 角色标签显示 | 通过 | 顶栏显示管理员/普通用户标签 |

#### `views/Plates.vue` — 车牌管理

| 检查项 | 结果 | 说明 |
|--------|------|------|
| 前端车牌号正则校验 | 通过 | 与后端一致的 PLATE_REGEX |
| 前端手机号正则校验 | 通过 | `^1[3-9]\d{9}$` |
| 无 v-html 使用 | 通过 | 全部使用 Vue 模板语法 |
| 删除二次确认 | 通过 | `ElMessageBox.confirm` |

#### `views/Users.vue` — 用户管理

| 检查项 | 结果 | 说明 |
|--------|------|------|
| 角色修改二次确认 | 通过 | 弹窗确认机制 |
| 密码重置二次确认 | 通过 | 弹窗确认 + 确认密码输入 |
| 密码长度前端校验 | 通过 | `min: 6` |
| 无 v-html 使用 | 通过 | 全部使用 Vue 模板语法 |

#### `views/Account.vue` — 账号设置

| 检查项 | 结果 | 说明 |
|--------|------|------|
| 修改密码需输入当前密码 | 通过 | currentPassword 字段 |
| 新密码确认校验 | 通过 | validator 检查一致性 |
| 无 v-html 使用 | 通过 | 全部使用 Vue 模板语法 |

#### `views/Login.vue` — 登录页

| 检查项 | 结果 | 说明 |
|--------|------|------|
| 登录失败不暴露具体原因 | 通过 | 统一提示 `"用户名或密码错误，请重新输入"` |
| 基于 role 路由跳转 | 通过 | admin -> /dashboard, user -> /plates |
| 强制改密跳转 | 通过 | forceChangePassword -> /account |
| **版本号暴露** | **风险** | `"车牌管理系统 v0.3.0"` 写在前端代码中，辅助攻击者判断版本 |

---

## 4. 安全需求清单对照表

### 4.1 后端工程师检查清单（第 7 节）

| # | 检查项 | 优先级 | 是否通过 | 备注 |
|---|--------|--------|----------|------|
| 1 | User 模型替代 Admin 模型，包含 role 字段 | P0 | **通过** | `models/user.py` 完整实现 |
| 2 | 所有数据库查询使用 SQLAlchemy ORM（参数化查询） | P0 | **通过** | 未发现字符串拼接 SQL |
| 3 | 用户管理接口添加 require_admin 依赖 | P0 | **通过** | `api/users.py` 路由级别 `dependencies=[Depends(require_admin)]` |
| 4 | 系统设置接口添加 require_admin 依赖 | P0 | **通过** | `api/settings.py` 路由级别 `dependencies=[Depends(require_admin)]` |
| 5 | JWT_SECRET 非空校验，启动时强制检查 | P0 | **通过** | `config.py:62` 空值抛出 RuntimeError |
| 6 | build_token 包含 {id, username, role, exp} | P0 | **通过** | `auth_service.py:23` + `security.py:60` |
| 7 | require_password_changed 查询 User 模型 | P0 | **通过** | `dependencies/auth.py:25` 查询 User 表 |
| 8 | 角色修改保护：禁止自改角色、保留最后 admin | P0 | **通过** | `users_service.py:39-57` |
| 9 | 手机号正则校验（后端 Pydantic validator） | P0 | **通过** | `schemas/plates.py:14-22` + `plates_service.py:115-116` |
| 10 | 车牌号正则校验保持不变 | P0 | **通过** | `plates_service.py:12` PLATE_REGEX |
| 11 | PlatePayload Schema 更新：移除旧字段，新增 parkingSpot | P0 | **通过** | `schemas/plates.py` 仅含合法字段 |
| 12 | PUT /settings 使用 Pydantic Schema | P1 | **通过** | `schemas/settings.py` UpdateSettingsPayload |
| 13 | 全量查询设置最大返回条数上限（5000） | P1 | **未通过** | list_plates 无条数上限 |
| 14 | 排序参数白名单校验 | P1 | **通过** | `plates_service.py:74` allowed_sort_fields |
| 15 | 请求体大小限制（1MB） | P1 | **通过** | `main.py:32-44` BodySizeLimitMiddleware |
| 16 | 登录限流补充 IP 级别限制 | P1 | **未通过** | 仅用户名级别限流 |
| 17 | 安全响应头中间件 | P1 | **部分通过** | 缺少 X-XSS-Protection: 0 和 Pragma: no-cache |
| 18 | 密码修改后旧 Token 失效 | P1 | **未通过** | 无 Token 失效机制 |
| 19 | 关键操作审计日志 | P1 | **未通过** | 无审计日志记录 |
| 20 | 错误响应不包含栈信息、SQL、文件路径 | P0 | **通过** | exceptions.py 500 返回通用消息 |

### 4.2 前端工程师检查清单（第 7 节）

| # | 检查项 | 优先级 | 是否通过 | 备注 |
|---|--------|--------|----------|------|
| 1 | 登录后存储 role 到 sessionStorage | P0 | **通过** | `useAuth.js:27` |
| 2 | 路由守卫基于 role 控制 | P0 | **通过** | `router/index.js:69` requireAdmin 检查 |
| 3 | 菜单基于 role 动态渲染 | P0 | **通过** | `Layout.vue:83-98` |
| 4 | 手机号前端 11 位正则校验 | P0 | **通过** | `Plates.vue:160` PHONE_REGEX |
| 5 | 车牌号前端格式校验 | P0 | **通过** | `Plates.vue:159` PLATE_REGEX |
| 6 | Token 存储从 localStorage 改为 sessionStorage | P1 | **通过** | 全部使用 sessionStorage |
| 7 | Axios 拦截器统一处理 401 | P0 | **通过** | `request.js:46-50` |
| 8 | 403 响应提示无权限但不暴露系统信息 | P0 | **通过** | `request.js:51-52` |
| 9 | 不使用 v-html | P0 | **通过** | 全局搜索无 v-html 和 innerHTML 使用 |
| 10 | 敏感操作二次确认弹窗 | P1 | **通过** | 删除车牌 ElMessageBox.confirm |

---

## 5. v0.3.0 开发前 16 项源码问题修复验证

| 编号 | 问题 | 状态 | 验证说明 |
|------|------|------|----------|
| CODE-01 | require_password_changed 仍查询 Admin 模型 | **已修复** | 现查询 User 模型 |
| CODE-02 | auth_service.login 未在 token 中包含 role | **已修复** | `build_token({"id": ..., "username": ..., "role": user.role})` |
| CODE-03 | auth_service.login 未返回 role 字段 | **已修复** | `"role": user.role` |
| CODE-04 | auth_service.get_me 未返回 role 字段 | **已修复** | `"role": user.role` |
| CODE-05 | plates_service 仍使用 vehicle_type 和 monthly_start | **已修复** | 已移除旧字段，使用 parking_spot |
| CODE-06 | PlatePayload Schema 缺少 parkingSpot | **已修复** | 新增 parkingSpot 字段 |
| CODE-07 | plates.py API 仍使用分页参数 | **已修复** | 改为全量查询 + 排序 |
| CODE-08 | settings.py 无 admin 角色校验 | **已修复** | 添加 `require_admin` 依赖 |
| CODE-09 | settings.py 更新使用裸 dict | **已修复** | 使用 `UpdateSettingsPayload` Pydantic Schema |
| CODE-10 | router.py 未注册 users 模块 | **已修复** | `api_router.include_router(users.router)` |
| CODE-11 | init_db.py 种子数据使用 Admin 模型 | **已修复** | 使用 User 模型 |
| CODE-12 | config.py JWT_SECRET 默认空字符串 | **已修复** | 启动时 validate_settings 校验非空 |
| CODE-13 | login_limiter.py 仅基于用户名限流，无 IP 级别限制 | **未修复** | 仍仅用户名级别限流 |
| CODE-14 | models/admin.py 仍为 Admin 模型 | **已修复** | 新增 User 模型，代码库使用 User |
| CODE-15 | 前端路由守卫仅检查 token 存在性 | **已修复** | 新增 requireAdmin 路由守卫 |
| CODE-16 | 前端 Token 存储于 localStorage | **已修复** | 迁移到 sessionStorage |

**修复率: 14/16（87.5%）**

---

## 6. 发现的问题清单

### V001 — 强制改密拦截范围不完整

- **风险等级**: 高
- **位置**: `app/dependencies/auth.py:20-28`, `app/api/auth.py:25-30`
- **描述**: `require_password_changed` 函数正确检查了 `force_change_password` 状态，但 `PUT /auth/password`（改密接口）使用的是 `get_current_user` 依赖而非 `require_password_changed`。这意味着强制改密用户在调用改密接口时是正常的。但问题是：`require_password_changed` 仅被需要鉴权的业务接口引用，如果存在未使用 `require_password_changed` 的接口，强制改密用户仍可访问。当前所有业务接口的路由级依赖都是 `require_password_changed`（plates、settings）或 `require_admin`（users），因此实际影响有限。但严格来说，强制改密用户应只能访问改密接口和 me 接口，不应访问任何其他接口。
- **复现步骤**:
  1. 管理员创建新用户（force_change_password=True）
  2. 新用户登录后获取 token
  3. 新用户使用 token 调用 `GET /plates` 接口
  4. 期望：403 拒绝；实际：403 拒绝（因为 plates 路由依赖 require_password_changed）
  5. 当前实现**恰好满足需求**，因为所有业务路由均经过 require_password_changed
- **修复建议**: 当前实现已通过路由级别的依赖链满足了强制改密拦截需求。建议在 `require_password_changed` 中添加注释说明设计意图，并确保未来新增接口也使用此依赖。

### V002 — 登录接口缺少 IP 级别限流

- **风险等级**: 高
- **位置**: `app/middleware/login_limiter.py`
- **描述**: 当前仅基于用户名进行限流（5 次失败锁定 15 分钟），未对 IP 地址进行限流。攻击者可以通过轮换用户名对同一 IP 发起大量登录请求，绕过用户名级别限流。在多用户场景下，攻击面从 1 个账户扩展到 N 个。
- **复现步骤**:
  1. 使用自动化脚本对 1000 个不同用户名发起登录请求
  2. 每个用户名尝试 4 次（不超过 5 次锁定）
  3. 总计 4000 次请求，无任何限流拦截
- **修复建议**:
  ```python
  # middleware/login_limiter.py
  ip_attempts: dict[str, dict[str, float]] = {}

  def check_ip_limit(ip: str) -> None:
      record = ip_attempts.get(ip)
      if not record:
          return
      lock_until = record.get("lock_until", 0)
      if lock_until > time.time():
          remain_minutes = int((lock_until - time.time() + 59) // 60)
          raise APIError(429, f"请求过于频繁，请 {remain_minutes} 分钟后重试")

  def record_ip_failure(ip: str) -> None:
      record = ip_attempts.get(ip, {"count": 0, "lock_until": 0})
      record["count"] = record.get("count", 0) + 1
      if record["count"] >= 20:  # IP 级别阈值更高
          record["lock_until"] = time.time() + 15 * 60
          record["count"] = 0
      ip_attempts[ip] = record
  ```
  在 `auth.py` login 路由中注入 `Request` 获取客户端 IP，并调用 IP 级别检查。

### V003 — 全量查询无条数上限

- **风险等级**: 中
- **位置**: `app/services/plates_service.py:51-85`
- **描述**: `list_plates` 函数返回全量车牌数据，无 LIMIT 上限。当车牌数据增长到万级时，单次查询加载全部数据可能导致内存溢出或响应超时。
- **修复建议**:
  ```python
  MAX_PLATES_LIMIT = 5000

  rows = db.execute(query).scalars()
  plate_list = [format_plate(row) for row in rows]
  if len(plate_list) > MAX_PLATES_LIMIT:
      raise APIError(400, f"数据量超过 {MAX_PLATES_LIMIT} 条，请使用搜索条件缩小范围")
  return {"list": plate_list}
  ```

### V004 — 安全响应头不完整

- **风险等级**: 低
- **位置**: `app/main.py:20-26`
- **描述**: 安全响应头中间件缺少 `X-XSS-Protection: 0`（禁用旧版浏览器 XSS 过滤器，因其本身有安全隐患）和 `Pragma: no-cache`（兼容旧代理）。当前已有 `X-Content-Type-Options: nosniff`、`X-Frame-Options: DENY`、`Cache-Control: no-store`。
- **修复建议**: 在 `SecurityHeadersMiddleware.dispatch` 中添加:
  ```python
  response.headers["X-XSS-Protection"] = "0"
  response.headers["Pragma"] = "no-cache"
  ```

### V005 — 异常日志使用 print 到 stdout

- **风险等级**: 低
- **位置**: `app/core/exceptions.py:47`
- **描述**: `handle_generic_error` 使用 `print(f"[Error] {exc}")` 记录异常。生产环境中异常信息可能包含数据库连接串、SQL 语句、文件路径等敏感信息，直接 print 到 stdout 后可能被容器日志系统收集，增加信息泄露风险。
- **修复建议**: 使用 Python 标准 `logging` 模块，并控制日志级别:
  ```python
  import logging
  logger = logging.getLogger("app")

  @app.exception_handler(Exception)
  async def handle_generic_error(_, exc: Exception) -> JSONResponse:
      logger.error("Unhandled exception", exc_info=True)
      return JSONResponse(
          status_code=500,
          content={"code": 500, "message": "服务器内部错误", "data": None},
      )
  ```

### V006 — 密码修改后旧 Token 不失效

- **风险等级**: 中
- **位置**: `app/services/auth_service.py:39-61`, `app/dependencies/auth.py`
- **描述**: 用户修改密码后，旧 Token 在过期前仍然有效。如果 Token 在修改密码前被窃取，攻击者可在 24 小时内继续使用旧 Token 访问系统。管理员重置密码场景下同样存在此问题。
- **修复建议**: 在 User 模型中记录 `password_changed_at` 时间戳，在 `require_password_changed` 中校验 Token 的 `iat` 是否早于 `password_changed_at`:
  ```python
  from datetime import datetime, UTC

  db_user = db.execute(select(User).where(User.id == user["id"])).scalar_one_or_none()
  if db_user and db_user.updated_at:
      token_iat = datetime.fromtimestamp(user.get("iat", 0), tz=UTC)
      if db_user.updated_at > token_iat:
          raise APIError(401, "密码已修改，请重新登录")
  ```

### V007 — 前端 Settings 页面无路由守卫

- **风险等级**: 低
- **位置**: `src/frontend/src/router/index.js:42-45`
- **描述**: `/settings` 页面未设置 `meta: { requireAdmin: true }`，普通用户可通过浏览器地址栏直接访问 /settings 页面。后端 settings 接口已添加 require_admin，因此实际无法获取或修改数据，但前端页面仍会渲染出来造成困惑。
- **修复建议**: 在 settings 路由中添加 `meta: { title: '系统设置', requireAdmin: true }`。

### V008 — 角色修改后旧 Token 不失效

- **风险等级**: 中
- **位置**: `app/dependencies/auth.py`
- **描述**: 管理员修改某用户角色后（如从 admin 降级为 user），该用户已颁发的 Token 中仍包含 `role: "admin"`，在 Token 过期前（最长 24h）仍可以 admin 身份访问系统。由于采用无状态 JWT 方案，这是已知的设计取舍。
- **修复建议**: 短期：在安全需求文档中明确记录此容忍度。长期：引入 Token 版本号或黑名单机制。

---

## 7. 问题统计

### 按风险等级

| 风险等级 | 数量 | 编号 |
|----------|------|------|
| **高** | 2 | V001, V002 |
| **中** | 3 | V003, V006, V008 |
| **低** | 3 | V004, V005, V007 |

### 按问题类型

| 类型 | 数量 | 编号 |
|------|------|------|
| 访问控制缺陷 | 3 | V001, V007, V008 |
| 拒绝服务 | 2 | V002, V003 |
| 会话管理缺陷 | 1 | V006 |
| 安全配置错误 | 2 | V004, V005 |

### 按修复优先级

| 优先级 | 数量 | 编号 |
|--------|------|------|
| 上线前必须修复 | 1 | V002（IP 限流） |
| 上线前建议修复 | 1 | V003（全量查询上限） |
| 上线后尽快修复 | 3 | V004, V005, V006, V007 |
| 已知设计取舍 | 2 | V001, V008 |

---

## 8. 总结与建议

### 8.1 积极发现

1. **核心鉴权架构健全**: JWT + role + require_admin/require_user 三层鉴权完整实现
2. **v0.3.0 开发前 16 项问题中 14 项已修复**（87.5%），后端工程师对安全需求的响应良好
3. **SQL 注入防护到位**: 全部使用 SQLAlchemy ORM 参数化查询
4. **输入校验完整**: Pydantic Schema + 正则校验覆盖所有关键输入
5. **XSS 防护到位**: 前端未使用 v-html，Vue 模板自动转义
6. **密码存储安全**: pbkdf2_sha256 + 600000 迭代
7. **Token 存储改进**: 从 localStorage 迁移到 sessionStorage
8. **全局错误处理规范**: 500 不泄露栈信息、SQL、文件路径

### 8.2 上线前行动项

| 优先级 | 行动项 | 预计工时 |
|--------|--------|----------|
| **必须** | V002: 补充 IP 级别登录限流 | 1h |
| **建议** | V003: 全量查询增加 5000 条上限 | 0.5h |
| **建议** | V004: 补全安全响应头 | 0.5h |
| **建议** | V007: Settings 页面添加路由守卫 | 5min |

### 8.3 上线后跟进

| 优先级 | 行动项 | 预计工时 |
|--------|--------|----------|
| P1 | V006: 密码修改后旧 Token 失效 | 2h |
| P1 | V005: 异常日志改用 logging 模块 | 0.5h |
| P1 | 审计日志（角色变更、密码重置、系统设置修改） | 4h |
| P2 | V008: 角色修改后 Token 失效机制 | 4h |
| P2 | HTTPS 强制配置 | 2h |
| P2 | 手机号脱敏（列表接口） | 1h |

### 8.4 上线建议

**结论: 修复 V002（IP 限流）后可上线。**

v0.3.0 安全基线达到 MVP 上线标准:
- P0 级安全需求 12 项中 12 项全部通过
- 高风险接口（用户管理、系统设置）均已添加 require_admin 鉴权
- SQL 注入和 XSS 防护到位
- JWT_SECRET 非空校验已实现

唯一阻断项是 V002（IP 级别限流），在多用户场景下是必要的暴力破解防护措施。建议修复后上线，其余中低风险问题在 v0.3.1 迭代中跟进。
