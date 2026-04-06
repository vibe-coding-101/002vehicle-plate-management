# 车牌管理系统 - API 接口规范 v0.3.0

**版本**: 0.3.0
**日期**: 2026-04-05
**作者**: 小虾米（软件架构师）
**基于**: v0.2.0 API 规范升级

---

## 变更摘要（v0.2.0 -> v0.3.0）

| 变更项 | 说明 |
|--------|------|
| 认证接口 | login 响应新增 role 字段；me 响应新增 role 字段 |
| 用户管理接口 | 新增 4 个接口：注册用户、用户列表、修改角色、重置密码 |
| 车牌管理接口 | 取消分页，移除 vehicleType/monthlyStart，新增 parkingSpot；搜索支持 4 字段，新增排序 |
| 全局鉴权 | 所有接口鉴权依赖中新增角色校验 |

---

## 全局约定

- **Base URL**: `/api/v1`
- **鉴权方式**: JWT Bearer Token（除 `POST /auth/login` 外，所有接口需在请求头携带 `Authorization: Bearer <token>`）
- **响应格式**: JSON
- **字符编码**: UTF-8
- **时间格式**: ISO 8601（`YYYY-MM-DDTHH:mm:ss.sssZ`）

### 统一响应结构

**成功响应**：

```json
{
  "code": 200,
  "message": "success",
  "data": { }
}
```

**列表响应（无分页）**：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "list": []
  }
}
```

**错误响应**：

```json
{
  "code": 400,
  "message": "车牌号格式不正确",
  "data": null
}
```

### 统一错误码

| HTTP 状态码 | code | 含义 |
|-------------|------|------|
| 400 | 400 | 请求参数错误（格式、缺失、非法值） |
| 401 | 401 | 未认证（Token 缺失或过期） |
| 403 | 403 | 无权限（角色不匹配或需强制改密） |
| 404 | 404 | 资源不存在 |
| 409 | 409 | 资源冲突（如车牌号/用户名重复） |
| 500 | 500 | 服务器内部错误 |

### 认证说明

1. 调用 `POST /auth/login` 获取 `token`（token 中包含 `id`, `username`, `role`）
2. 后续请求在 Header 中携带 `Authorization: Bearer <token>`
3. Token 有效期 24 小时，过期返回 401，前端需跳转登录页
4. Token 验证失败（篡改、格式错误）返回 401
5. 角色不匹配返回 403

---

## 权限矩阵

| 接口 | 方法 | 路径 | admin | user | 未认证 |
|------|------|------|-------|------|--------|
| 登录 | POST | /auth/login | - | - | Y |
| 修改密码 | PUT | /auth/password | Y | Y | - |
| 获取当前用户 | GET | /auth/me | Y | Y | - |
| 注册用户 | POST | /users | Y | - | - |
| 用户列表 | GET | /users | Y | - | - |
| 修改用户角色 | PUT | /users/:id/role | Y | - | - |
| 重置用户密码 | PUT | /users/:id/password | Y | - | - |
| 车牌列表 | GET | /plates | Y | Y | - |
| 车牌详情 | GET | /plates/:id | Y | Y | - |
| 新增车牌 | POST | /plates | Y | Y | - |
| 编辑车牌 | PUT | /plates/:id | Y | Y | - |
| 删除车牌 | DELETE | /plates/:id | Y | Y | - |
| 搜索车牌 | GET | /plates/search | Y | Y | - |
| 进出记录列表 | GET | /records | Y | Y | - |
| 登记进场 | POST | /records | Y | Y | - |
| 登记出场 | PUT | /records/:id/exit | Y | Y | - |
| 导出记录 | GET | /records/export | Y | Y | - |
| 检查在场状态 | GET | /records/check-in | Y | Y | - |
| 统计-车位概览 | GET | /stats/parking-overview | Y | Y | - |
| 统计-高峰分析 | GET | /stats/peak-hours | Y | Y | - |
| 统计-收入统计 | GET | /stats/revenue | Y | - | - |
| 获取设置 | GET | /settings | Y | - | - |
| 更新设置 | PUT | /settings | Y | - | - |
| 健康检查 | GET | /health | Y | Y | - |

> 说明：Y 表示可访问，- 表示不可访问。user 角色访问 admin 专属接口返回 403。

---

## 接口清单

---

### 1. 认证模块

#### 1.1 用户登录

- **路径**: `POST /api/v1/auth/login`
- **描述**: 用户登录，返回 JWT Token（含角色信息）
- **鉴权**: 无需鉴权
- **请求体**:

```json
{
  "username": "string, 必填, 用户名",
  "password": "string, 必填, 密码"
}
```

- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "token": "eyJhbGciOiJIUzI1NiIs...",
    "expiresIn": 86400,
    "forceChangePassword": false,
    "role": "admin"
  }
}
```

**变更说明**：
- 新增 `role` 字段，值为 `admin` 或 `user`
- 前端需存储 role 用于菜单渲染和路由守卫

- **错误码**:

| 错误码 | 含义 |
|--------|------|
| 400 | 用户名或密码为空 |
| 401 | 用户名或密码错误 |

---

#### 1.2 修改密码

- **路径**: `PUT /api/v1/auth/password`
- **描述**: 修改当前用户密码（所有已登录用户可用）
- **请求头**: `Authorization: Bearer <token>`
- **请求体**:

```json
{
  "currentPassword": "string, 必填, 当前密码",
  "newPassword": "string, 必填, 新密码, 最少6位",
  "confirmPassword": "string, 必填, 确认新密码"
}
```

- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "密码修改成功",
  "data": null
}
```

- **错误码**:

| 错误码 | 含义 |
|--------|------|
| 400 | 新密码少于6位 / 新密码与确认密码不一致 / 字段缺失 |
| 401 | 当前密码错误 |
| 403 | 需要先修改初始密码（force_change_password=true 时仅允许访问此接口和 me 接口） |

---

#### 1.3 获取当前用户信息

- **路径**: `GET /api/v1/auth/me`
- **描述**: 获取当前登录用户信息（含角色）
- **请求头**: `Authorization: Bearer <token>`
- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "id": 1,
    "username": "admin",
    "role": "admin",
    "forceChangePassword": false
  }
}
```

**变更说明**：
- 新增 `role` 字段
- 需要强制改密时仍可访问此接口

---

### 2. 用户管理模块（新增）

> 以下接口仅管理员（role=admin）可访问。

#### 2.1 注册用户

- **路径**: `POST /api/v1/users`
- **描述**: 管理员创建新用户
- **鉴权**: 需要管理员角色
- **请求头**: `Authorization: Bearer <token>`
- **请求体**:

```json
{
  "username": "string, 必填, 用户名, 2-64字符, 唯一",
  "password": "string, 必填, 初始密码, 最少6位",
  "role": "string, 必填, admin | user"
}
```

- **成功响应** (`201`):

```json
{
  "code": 201,
  "message": "用户创建成功",
  "data": {
    "id": 2,
    "username": "zhangsan",
    "role": "user",
    "forceChangePassword": true,
    "createdAt": "2026-04-05T10:00:00.000Z",
    "updatedAt": "2026-04-05T10:00:00.000Z"
  }
}
```

**业务逻辑**：
- 新创建的用户默认 `forceChangePassword = true`，首次登录需强制改密
- 不允许创建与现有用户名重复的用户

- **错误码**:

| 错误码 | 含义 |
|--------|------|
| 400 | 用户名或密码为空 / 密码少于6位 / role 值不合法 |
| 403 | 非管理员角色 |
| 409 | 用户名已存在 |

---

#### 2.2 获取用户列表

- **路径**: `GET /api/v1/users`
- **描述**: 获取所有用户列表（管理员）
- **鉴权**: 需要管理员角色
- **请求头**: `Authorization: Bearer <token>`
- **查询参数**: 无（全量返回）

- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "list": [
      {
        "id": 1,
        "username": "admin",
        "role": "admin",
        "forceChangePassword": false,
        "createdAt": "2026-04-02T08:00:00.000Z",
        "updatedAt": "2026-04-02T08:00:00.000Z"
      },
      {
        "id": 2,
        "username": "zhangsan",
        "role": "user",
        "forceChangePassword": false,
        "createdAt": "2026-04-05T10:00:00.000Z",
        "updatedAt": "2026-04-05T10:00:00.000Z"
      }
    ]
  }
}
```

- **错误码**:

| 错误码 | 含义 |
|--------|------|
| 403 | 非管理员角色 |

---

#### 2.3 修改用户角色

- **路径**: `PUT /api/v1/users/:id/role`
- **描述**: 修改指定用户的角色
- **鉴权**: 需要管理员角色
- **请求头**: `Authorization: Bearer <token>`
- **路径参数**: `id` - 用户 ID
- **请求体**:

```json
{
  "role": "string, 必填, admin | user"
}
```

- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "角色修改成功",
  "data": {
    "id": 2,
    "username": "zhangsan",
    "role": "admin",
    "forceChangePassword": false,
    "createdAt": "2026-04-05T10:00:00.000Z",
    "updatedAt": "2026-04-05T12:00:00.000Z"
  }
}
```

**业务逻辑**：
- 不允许修改自己的角色（防止管理员把自己降级后无管理员）
- 至少保留一个 admin 角色用户（最后一个 admin 不能被降级）

- **错误码**:

| 错误码 | 含义 |
|--------|------|
| 400 | role 值不合法 |
| 403 | 非管理员角色 / 试图修改自己的角色 / 试图降级最后一个管理员 |
| 404 | 用户不存在 |

---

#### 2.4 重置用户密码

- **路径**: `PUT /api/v1/users/:id/password`
- **描述**: 管理员重置指定用户的密码
- **鉴权**: 需要管理员角色
- **请求头**: `Authorization: Bearer <token>`
- **路径参数**: `id` - 用户 ID
- **请求体**:

```json
{
  "newPassword": "string, 必填, 新密码, 最少6位"
}
```

- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "密码重置成功",
  "data": null
}
```

**业务逻辑**：
- 重置密码后，该用户的 `forceChangePassword` 设为 `true`
- 被重置用户下次登录需强制修改密码
- 不需要提供原密码（管理员权限）

- **错误码**:

| 错误码 | 含义 |
|--------|------|
| 400 | 新密码为空 / 少于6位 |
| 403 | 非管理员角色 |
| 404 | 用户不存在 |

---

### 3. 车牌管理模块

#### 3.1 获取车牌列表

- **路径**: `GET /api/v1/plates`
- **描述**: 获取车牌列表，全量返回，支持多字段搜索和排序
- **鉴权**: 所有已登录用户
- **请求头**: `Authorization: Bearer <token>`
- **查询参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| plateNumber | string | 否 | 按车牌号模糊搜索 |
| ownerName | string | 否 | 按业主姓名模糊搜索 |
| phone | string | 否 | 按手机号模糊搜索 |
| parkingSpot | string | 否 | 按车位号模糊搜索 |
| sortBy | string | 否 | 排序字段：parking_spot / monthly_end，默认 parking_spot |
| sortOrder | string | 否 | asc / desc，默认 asc |

**变更说明**：
- **取消分页**：不再返回 `total`, `page`, `pageSize`，直接返回全量 `list`
- **取消 keyword 参数**：替换为 4 个独立搜索字段
- **取消 vehicleType 参数**：已移除车辆类型字段
- **新增排序**：支持按车位号或到期时间排序

**搜索逻辑**：
- 多个搜索字段同时传入时取 AND 条件
- 所有搜索字段均为模糊匹配（LIKE %keyword%）
- 不传搜索参数时返回全量数据

- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "list": [
      {
        "id": 1,
        "plateNumber": "京A12345",
        "ownerName": "张三",
        "phone": "13800138000",
        "parkingSpot": "A-101",
        "monthlyEnd": "2026-04-30",
        "remark": "",
        "createdAt": "2026-04-01T10:00:00.000Z",
        "updatedAt": "2026-04-01T10:00:00.000Z"
      }
    ]
  }
}
```

---

#### 3.2 获取车牌详情

- **路径**: `GET /api/v1/plates/:id`
- **描述**: 获取单个车牌详情
- **鉴权**: 所有已登录用户
- **请求头**: `Authorization: Bearer <token>`
- **路径参数**: `id` - 车牌记录 ID
- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "id": 1,
    "plateNumber": "京A12345",
    "ownerName": "张三",
    "phone": "13800138000",
    "parkingSpot": "A-101",
    "monthlyEnd": "2026-04-30",
    "remark": "",
    "createdAt": "2026-04-01T10:00:00.000Z",
    "updatedAt": "2026-04-01T10:00:00.000Z"
  }
}
```

- **错误码**:

| 错误码 | 含义 |
|--------|------|
| 404 | 车牌记录不存在 |

---

#### 3.3 新增车牌

- **路径**: `POST /api/v1/plates`
- **描述**: 登记新车牌
- **鉴权**: 所有已登录用户
- **请求头**: `Authorization: Bearer <token>`
- **请求体**:

```json
{
  "plateNumber": "string, 必填, 车牌号（中国大陆格式）",
  "ownerName": "string, 必填, 业主姓名",
  "phone": "string, 选填, 11位手机号",
  "parkingSpot": "string, 选填, 车位号",
  "monthlyEnd": "string, 选填, YYYY-MM-DD",
  "remark": "string, 选填, 备注"
}
```

**变更说明**：
- **移除** `vehicleType` 字段
- **移除** `monthlyStart` 字段
- **新增** `parkingSpot` 字段
- `phone` 新增 11 位校验

**车牌号格式校验规则**（不变）：
- 普通蓝牌：`^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤川青藏琼宁][A-Z][A-Z0-9]{5}$`
- 新能源绿牌：`^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤川青藏琼宁][A-Z][A-Z0-9]{6}$`

**手机号校验规则**：
- 正则：`^1[3-9]\d{9}$`
- 前后端均需校验

- **成功响应** (`201`):

```json
{
  "code": 201,
  "message": "车牌登记成功",
  "data": {
    "id": 1,
    "plateNumber": "京A12345",
    "ownerName": "张三",
    "phone": "13800138000",
    "parkingSpot": "A-101",
    "monthlyEnd": "2026-04-30",
    "remark": "",
    "createdAt": "2026-04-05T10:00:00.000Z",
    "updatedAt": "2026-04-05T10:00:00.000Z"
  }
}
```

- **错误码**:

| 错误码 | 含义 |
|--------|------|
| 400 | 必填字段缺失 / 车牌号格式不正确 / 手机号格式不正确（非11位） |
| 409 | 车牌号已存在 |

---

#### 3.4 编辑车牌

- **路径**: `PUT /api/v1/plates/:id`
- **描述**: 编辑已有车牌信息
- **鉴权**: 所有已登录用户
- **请求头**: `Authorization: Bearer <token>`
- **路径参数**: `id` - 车牌记录 ID
- **请求体**:

```json
{
  "plateNumber": "string, 必填",
  "ownerName": "string, 必填",
  "phone": "string, 选填, 11位手机号",
  "parkingSpot": "string, 选填, 车位号",
  "monthlyEnd": "string, 选填, YYYY-MM-DD",
  "remark": "string, 选填"
}
```

- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "车牌信息更新成功",
  "data": {
    "id": 1,
    "plateNumber": "京A12345",
    "ownerName": "张三",
    "phone": "13900139000",
    "parkingSpot": "A-102",
    "monthlyEnd": "2026-05-31",
    "remark": "已续费",
    "createdAt": "2026-04-05T10:00:00.000Z",
    "updatedAt": "2026-04-06T14:00:00.000Z"
  }
}
```

- **错误码**:

| 错误码 | 含义 |
|--------|------|
| 400 | 必填字段缺失 / 车牌号格式不正确 / 手机号格式不正确 |
| 404 | 车牌记录不存在 |
| 409 | 车牌号与其他记录冲突 |

---

#### 3.5 删除车牌

- **路径**: `DELETE /api/v1/plates/:id`
- **描述**: 删除车牌记录（前端需二次确认）
- **鉴权**: 所有已登录用户
- **请求头**: `Authorization: Bearer <token>`
- **路径参数**: `id` - 车牌记录 ID
- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "车牌删除成功",
  "data": null
}
```

- **错误码**:

| 错误码 | 含义 |
|--------|------|
| 404 | 车牌记录不存在 |

---

#### 3.6 搜索车牌（自动补全）

- **路径**: `GET /api/v1/plates/search`
- **描述**: 进出记录登记时，输入车牌号自动匹配已登记车辆
- **鉴权**: 所有已登录用户
- **请求头**: `Authorization: Bearer <token>`
- **查询参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| q | string | 是 | 车牌号前缀，最少 1 个字符 |
| limit | integer | 否 | 返回条数，默认 10 |

- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "success",
  "data": [
    {
      "id": 1,
      "plateNumber": "京A12345",
      "ownerName": "张三",
      "parkingSpot": "A-101"
    }
  ]
}
```

**变更说明**：
- 响应中移除 `vehicleType` 字段
- 响应中新增 `parkingSpot` 字段

---

### 4. 进出记录模块

> 进出记录模块接口无变更，延续 v0.2.0 规范。以下列出接口概览，详细规范参见 v0.2.0 API 文档。

#### 4.1 获取进出记录列表

- **路径**: `GET /api/v1/records`
- **鉴权**: 所有已登录用户

#### 4.2 登记进场

- **路径**: `POST /api/v1/records`
- **鉴权**: 所有已登录用户

#### 4.3 登记出场

- **路径**: `PUT /api/v1/records/:id/exit`
- **鉴权**: 所有已登录用户

#### 4.4 导出进出记录

- **路径**: `GET /api/v1/records/export`
- **鉴权**: 所有已登录用户

#### 4.5 检查车牌在场状态

- **路径**: `GET /api/v1/records/check-in`
- **鉴权**: 所有已登录用户

---

### 5. 统计看板模块

> 统计看板模块接口无变更，延续 v0.2.0 规范。

#### 5.1 实时车位概览

- **路径**: `GET /api/v1/stats/parking-overview`
- **鉴权**: 所有已登录用户

#### 5.2 高峰时段分析

- **路径**: `GET /api/v1/stats/peak-hours`
- **鉴权**: 所有已登录用户

#### 5.3 收入统计

- **路径**: `GET /api/v1/stats/revenue`
- **鉴权**: 仅管理员

**变更说明**：收入统计接口新增管理员限制，普通用户无权查看财务数据。

---

### 6. 系统设置模块

> 系统设置模块接口无变更，但鉴权从"所有已登录用户"变更为"仅管理员"。

#### 6.1 获取系统设置

- **路径**: `GET /api/v1/settings`
- **鉴权**: 仅管理员（变更）

#### 6.2 更新系统设置

- **路径**: `PUT /api/v1/settings`
- **鉴权**: 仅管理员（变更）

---

## 数据模型定义

### User（用户 - 新增）

```json
{
  "id": "integer, auto-increment",
  "username": "string, 2-64 chars, unique",
  "passwordHash": "string, pbkdf2_sha256 hash",
  "role": "enum: admin | user",
  "forceChangePassword": "boolean, default true for new users",
  "createdAt": "string (datetime)",
  "updatedAt": "string (datetime)"
}
```

### Plate（车牌 - 变更）

```json
{
  "id": "integer, auto-increment",
  "plateNumber": "string, 中国大陆车牌格式, unique",
  "ownerName": "string, max 128 chars",
  "phone": "string | null, 11位手机号格式",
  "parkingSpot": "string | null, max 32 chars",
  "monthlyEnd": "string (date) | null, YYYY-MM-DD",
  "remark": "string | null, max 500 chars",
  "createdAt": "string (datetime)",
  "updatedAt": "string (datetime)"
}
```

**v0.2.0 字段变更对照**：

| v0.2.0 字段 | v0.3.0 字段 | 变更 |
|-------------|-------------|------|
| vehicleType | (移除) | 不再区分月租/临时 |
| monthlyStart | (移除) | 仅保留截止日期 |
| - | parkingSpot | 新增车位号 |
| phone | phone | 新增 11 位校验 |

### Record（进出记录 - 无变更）

延续 v0.2.0 定义。

### Setting（系统设置 - 无变更）

延续 v0.2.0 定义。

---

## 接口与功能覆盖矩阵

| 功能 | API 接口 | 角色要求 |
|------|----------|----------|
| 用户登录 | `POST /auth/login` | 无 |
| 修改密码 | `PUT /auth/password` | 所有用户 |
| 查看个人信息 | `GET /auth/me` | 所有用户 |
| 创建用户 | `POST /users` | admin |
| 查看用户列表 | `GET /users` | admin |
| 修改用户角色 | `PUT /users/:id/role` | admin |
| 重置用户密码 | `PUT /users/:id/password` | admin |
| 车牌列表（全量） | `GET /plates` | 所有用户 |
| 车牌详情 | `GET /plates/:id` | 所有用户 |
| 新增车牌 | `POST /plates` | 所有用户 |
| 编辑车牌 | `PUT /plates/:id` | 所有用户 |
| 删除车牌 | `DELETE /plates/:id` | 所有用户 |
| 搜索车牌 | `GET /plates/search` | 所有用户 |
| 进出记录列表 | `GET /records` | 所有用户 |
| 登记进场 | `POST /records` | 所有用户 |
| 登记出场 | `PUT /records/:id/exit` | 所有用户 |
| 导出记录 | `GET /records/export` | 所有用户 |
| 检查在场状态 | `GET /records/check-in` | 所有用户 |
| 车位概览 | `GET /stats/parking-overview` | 所有用户 |
| 高峰分析 | `GET /stats/peak-hours` | 所有用户 |
| 收入统计 | `GET /stats/revenue` | admin |
| 获取设置 | `GET /settings` | admin |
| 更新设置 | `PUT /settings` | admin |
