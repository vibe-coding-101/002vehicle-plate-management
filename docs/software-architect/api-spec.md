# 车牌管理系统 - API 接口规范

**版本**: 0.1.0
**日期**: 2026-04-02
**作者**: 小虾米（软件架构师）

---

## 全局约定

- **Base URL**: `/api/v1`
- **鉴权方式**: JWT Bearer Token（除 `POST /auth/login` 外，所有接口需在请求头携带 `Authorization: Bearer <token>`）
- **响应格式**: JSON
- **字符编码**: UTF-8
- **时间格式**: ISO 8601（`YYYY-MM-DDTHH:mm:ss.sssZ`）
- **分页参数**: `page`（从 1 开始）、`pageSize`（默认 20，可选 10/20/50）

### 统一响应结构

**成功响应**：

```json
{
  "code": 200,
  "message": "success",
  "data": { }
}
```

**分页响应**：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "list": [],
    "total": 100,
    "page": 1,
    "pageSize": 20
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
| 403 | 403 | 无权限 |
| 404 | 404 | 资源不存在 |
| 409 | 409 | 资源冲突（如车牌号重复） |
| 500 | 500 | 服务器内部错误 |

### 认证说明

1. 调用 `POST /auth/login` 获取 `token`
2. 后续请求在 Header 中携带 `Authorization: Bearer <token>`
3. Token 有效期 24 小时，过期返回 401，前端需跳转登录页
4. Token 验证失败（篡改、格式错误）返回 401

---

## 接口清单

---

### 1. 认证模块

#### 1.1 管理员登录

- **路径**: `POST /api/v1/auth/login`
- **描述**: 管理员登录，返回 JWT Token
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
    "forceChangePassword": true
  }
}
```

- **错误码**:

| 错误码 | 含义 |
|--------|------|
| 400 | 用户名或密码为空 |
| 401 | 用户名或密码错误 |

---

#### 1.2 修改密码

- **路径**: `PUT /api/v1/auth/password`
- **描述**: 修改当前管理员密码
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
| 400 | 新密码少于6位 / 新密码与确认密码不一致 |
| 401 | 当前密码错误 |

---

#### 1.3 获取当前用户信息

- **路径**: `GET /api/v1/auth/me`
- **描述**: 获取当前登录管理员信息
- **请求头**: `Authorization: Bearer <token>`
- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "id": 1,
    "username": "admin",
    "forceChangePassword": false
  }
}
```

---

### 2. 车牌管理模块

#### 2.1 获取车牌列表

- **路径**: `GET /api/v1/plates`
- **描述**: 分页获取车牌列表，支持搜索
- **请求头**: `Authorization: Bearer <token>`
- **查询参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| page | integer | 否 | 页码，默认 1 |
| pageSize | integer | 否 | 每页条数，默认 20，可选 10/20/50 |
| keyword | string | 否 | 搜索关键词（匹配车牌号或业主姓名） |
| vehicleType | string | 否 | 车辆类型筛选：monthly / temporary |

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
        "vehicleType": "monthly",
        "monthlyStart": "2026-04-01",
        "monthlyEnd": "2026-04-30",
        "remark": "",
        "createdAt": "2026-04-01T10:00:00.000Z",
        "updatedAt": "2026-04-01T10:00:00.000Z"
      }
    ],
    "total": 50,
    "page": 1,
    "pageSize": 20
  }
}
```

---

#### 2.2 获取车牌详情

- **路径**: `GET /api/v1/plates/:id`
- **描述**: 获取单个车牌详情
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
    "vehicleType": "monthly",
    "monthlyStart": "2026-04-01",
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

#### 2.3 新增车牌

- **路径**: `POST /api/v1/plates`
- **描述**: 登记新车牌
- **请求头**: `Authorization: Bearer <token>`
- **请求体**:

```json
{
  "plateNumber": "string, 必填, 车牌号（中国大陆格式）",
  "ownerName": "string, 必填, 业主姓名",
  "phone": "string, 选填, 联系电话",
  "vehicleType": "string, 必填, monthly | temporary",
  "monthlyStart": "string, 月租时必填, YYYY-MM-DD",
  "monthlyEnd": "string, 月租时必填, YYYY-MM-DD",
  "remark": "string, 选填, 备注"
}
```

**车牌号格式校验规则**：
- 普通蓝牌：`^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤川青藏琼宁][A-Z][A-Z0-9]{5}$`
- 新能源绿牌：`^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤川青藏琼宁][A-Z][A-Z0-9]{6}$`
- 综合正则：支持 7 位（普通）和 8 位（新能源）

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
    "vehicleType": "monthly",
    "monthlyStart": "2026-04-01",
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
| 400 | 必填字段缺失 / 车牌号格式不正确 / 月租车辆缺少有效期 |
| 409 | 车牌号已存在 |

---

#### 2.4 编辑车牌

- **路径**: `PUT /api/v1/plates/:id`
- **描述**: 编辑已有车牌信息
- **请求头**: `Authorization: Bearer <token>`
- **路径参数**: `id` - 车牌记录 ID
- **请求体**:

```json
{
  "plateNumber": "string, 必填",
  "ownerName": "string, 必填",
  "phone": "string, 选填",
  "vehicleType": "string, 必填, monthly | temporary",
  "monthlyStart": "string, 月租时必填",
  "monthlyEnd": "string, 月租时必填",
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
    "vehicleType": "temporary",
    "monthlyStart": null,
    "monthlyEnd": null,
    "remark": "已转临时",
    "createdAt": "2026-04-01T10:00:00.000Z",
    "updatedAt": "2026-04-02T14:00:00.000Z"
  }
}
```

- **错误码**:

| 错误码 | 含义 |
|--------|------|
| 400 | 必填字段缺失 / 车牌号格式不正确 |
| 404 | 车牌记录不存在 |
| 409 | 车牌号与其他记录冲突 |

---

#### 2.5 删除车牌

- **路径**: `DELETE /api/v1/plates/:id`
- **描述**: 删除车牌记录（前端需二次确认）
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

#### 2.6 搜索车牌（自动补全）

- **路径**: `GET /api/v1/plates/search`
- **描述**: 进出记录登记时，输入车牌号自动匹配已登记车辆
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
      "vehicleType": "monthly"
    }
  ]
}
```

---

### 3. 进出记录模块

#### 3.1 获取进出记录列表

- **路径**: `GET /api/v1/records`
- **描述**: 分页获取进出记录列表，支持多条件筛选
- **请求头**: `Authorization: Bearer <token>`
- **查询参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| page | integer | 否 | 页码，默认 1 |
| pageSize | integer | 否 | 每页条数，默认 20 |
| plateNumber | string | 否 | 车牌号模糊搜索 |
| vehicleType | string | 否 | 车辆类型：monthly / temporary / unregistered |
| status | string | 否 | 状态：in / out |
| startDate | string | 否 | 进场时间起始，YYYY-MM-DD |
| endDate | string | 否 | 进场时间截止，YYYY-MM-DD |
| sortBy | string | 否 | 排序字段，默认 entry_time |
| sortOrder | string | 否 | asc / desc，默认 desc |

- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "list": [
      {
        "id": 1,
        "plateId": 1,
        "plateNumber": "京A12345",
        "vehicleType": "monthly",
        "entryTime": "2026-04-02T08:00:00.000Z",
        "exitTime": "2026-04-02T18:30:00.000Z",
        "durationMinutes": 630,
        "fee": 0,
        "status": "out",
        "createdAt": "2026-04-02T08:00:00.000Z"
      }
    ],
    "total": 200,
    "page": 1,
    "pageSize": 20
  }
}
```

---

#### 3.2 登记进场

- **路径**: `POST /api/v1/records`
- **描述**: 记录车辆进场
- **请求头**: `Authorization: Bearer <token>`
- **请求体**:

```json
{
  "plateNumber": "string, 必填, 车牌号",
  "entryTime": "string, 选填, 进场时间, 默认当前时间"
}
```

- **业务逻辑**：
  1. 根据 `plateNumber` 查询 `plate` 表
  2. 已登记：自动填充 `vehicleType`，关联 `plateId`
  3. 未登记：`vehicleType = "unregistered"`，`plateId = null`
  4. 检查是否存在同一车牌的未出场记录（`status = "in"`），存在则返回 409

- **成功响应** (`201`):

```json
{
  "code": 201,
  "message": "进场登记成功",
  "data": {
    "id": 1,
    "plateId": 1,
    "plateNumber": "京A12345",
    "vehicleType": "monthly",
    "entryTime": "2026-04-02T08:00:00.000Z",
    "exitTime": null,
    "durationMinutes": null,
    "fee": 0,
    "status": "in",
    "registered": true,
    "createdAt": "2026-04-02T08:00:00.000Z"
  }
}
```

- **错误码**:

| 错误码 | 含义 |
|--------|------|
| 400 | 车牌号为空 |
| 409 | 该车牌存在未出场记录（返回已有在场记录信息供确认） |

---

#### 3.3 登记出场

- **路径**: `PUT /api/v1/records/:id/exit`
- **描述**: 记录车辆出场，自动计算停留时长和费用
- **请求头**: `Authorization: Bearer <token>`
- **路径参数**: `id` - 进出记录 ID
- **请求体**:

```json
{
  "exitTime": "string, 选填, 出场时间, 默认当前时间"
}
```

- **费用计算逻辑**：
  1. 从 `setting` 表读取收费标准
  2. 计算停留时长（分钟）= exitTime - entryTime
  3. 停留时长 <= 免费时长：`fee = 0`
  4. 月租车辆：`fee = 0`
  5. 临时/未登记车辆：
     - `fee = temp_first_hour_rate`（首小时，不足 1 小时按 1 小时计）
     - `fee += ceil((durationMinutes - 60) / 60) * temp_addon_hour_rate`（后续每小时，不足 1 小时按 1 小时计）

- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "出场登记成功",
  "data": {
    "id": 1,
    "plateId": 1,
    "plateNumber": "京A12345",
    "vehicleType": "temporary",
    "entryTime": "2026-04-02T08:00:00.000Z",
    "exitTime": "2026-04-02T11:30:00.000Z",
    "durationMinutes": 210,
    "fee": 11,
    "status": "out",
    "feeDetail": {
      "freeMinutes": 15,
      "billableMinutes": 195,
      "firstHourRate": 5,
      "addonHourRate": 3,
      "addonHours": 3,
      "total": 11
    },
    "createdAt": "2026-04-02T08:00:00.000Z",
    "updatedAt": "2026-04-02T11:30:00.000Z"
  }
}
```

- **错误码**:

| 错误码 | 含义 |
|--------|------|
| 404 | 记录不存在 |
| 400 | 该记录已出场 / 出场时间早于进场时间 |

---

#### 3.4 导出进出记录

- **路径**: `GET /api/v1/records/export`
- **描述**: 导出当前筛选条件下的进出记录为 CSV 文件
- **请求头**: `Authorization: Bearer <token>`
- **查询参数**: 与 3.1 列表接口的筛选参数一致（不含分页参数）

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| plateNumber | string | 否 | 车牌号模糊搜索 |
| vehicleType | string | 否 | 车辆类型筛选 |
| status | string | 否 | 状态筛选 |
| startDate | string | 否 | 进场时间起始 |
| endDate | string | 否 | 进场时间截止 |

- **成功响应** (`200`):
  - Content-Type: `text/csv; charset=utf-8`
  - Content-Disposition: `attachment; filename="进出记录_20260401_20260402.csv"`
  - BOM 头（`\uFEFF`）确保 Excel 正确识别中文
  - CSV 列：序号, 车牌号, 车辆类型, 进场时间, 出场时间, 停留时长(分钟), 应收金额(元), 状态

- **错误码**:

| 错误码 | 含义 |
|--------|------|
| 400 | 导出日期范围超过 365 天 |

---

#### 3.5 检查车牌在场状态

- **路径**: `GET /api/v1/records/check-in`
- **描述**: 进场登记前检查该车牌是否已有未出场记录
- **请求头**: `Authorization: Bearer <token>`
- **查询参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| plateNumber | string | 是 | 车牌号 |

- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "hasActiveRecord": true,
    "record": {
      "id": 5,
      "plateNumber": "京A12345",
      "entryTime": "2026-04-02T08:00:00.000Z"
    }
  }
}
```

---

### 4. 统计看板模块

#### 4.1 实时车位概览

- **路径**: `GET /api/v1/stats/parking-overview`
- **描述**: 获取当前车位占用情况
- **请求头**: `Authorization: Bearer <token>`
- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "totalSpots": 100,
    "occupiedSpots": 45,
    "availableSpots": 55,
    "occupancyRate": 0.45,
    "monthlyIn": 30,
    "temporaryIn": 15,
    "lastUpdated": "2026-04-02T14:30:00.000Z"
  }
}
```

---

#### 4.2 高峰时段分析

- **路径**: `GET /api/v1/stats/peak-hours`
- **描述**: 获取指定时间范围内每小时的平均进场量
- **请求头**: `Authorization: Bearer <token>`
- **查询参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| days | integer | 否 | 统计天数，默认 7，可选 7 / 30 |

- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "days": 7,
    "hours": [
      { "hour": 0, "avgCount": 0.5 },
      { "hour": 1, "avgCount": 0.2 },
      { "hour": 7, "avgCount": 12.3 },
      { "hour": 8, "avgCount": 25.1 },
      { "hour": 9, "avgCount": 18.6 }
    ],
    "topPeakHours": [
      { "hour": 8, "avgCount": 25.1 },
      { "hour": 17, "avgCount": 22.7 },
      { "hour": 9, "avgCount": 18.6 }
    ]
  }
}
```

> `hours` 数组固定包含 0-23 共 24 个元素。

---

#### 4.3 收入统计

- **路径**: `GET /api/v1/stats/revenue`
- **描述**: 获取当月收入汇总和近 6 个月趋势
- **请求头**: `Authorization: Bearer <token>`
- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "currentMonth": {
      "month": "2026-04",
      "temporaryIncome": 3500.0,
      "monthlyIncome": 6000.0,
      "totalIncome": 9500.0
    },
    "monthlyTrend": [
      { "month": "2025-11", "temporaryIncome": 2800.0, "monthlyIncome": 5400.0 },
      { "month": "2025-12", "temporaryIncome": 3100.0, "monthlyIncome": 5600.0 },
      { "month": "2026-01", "temporaryIncome": 2900.0, "monthlyIncome": 5800.0 },
      { "month": "2026-02", "temporaryIncome": 3200.0, "monthlyIncome": 5800.0 },
      { "month": "2026-03", "temporaryIncome": 3400.0, "monthlyIncome": 6000.0 },
      { "month": "2026-04", "temporaryIncome": 3500.0, "monthlyIncome": 6000.0 }
    ]
  }
}
```

**月租收入计算说明**：
- 当月月租收入 = 当月新增/续费的月租车辆数 * 月租费率
- 月租收入在月租车辆登记/续费时按月计入，而非每日分摊

---

### 5. 系统设置模块

#### 5.1 获取系统设置

- **路径**: `GET /api/v1/settings`
- **描述**: 获取所有系统配置项
- **请求头**: `Authorization: Bearer <token>`
- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "totalSpots": 100,
    "monthlyRate": 200,
    "tempFirstHourRate": 5,
    "tempAddonHourRate": 3,
    "freeDurationMinutes": 15
  }
}
```

---

#### 5.2 更新系统设置

- **路径**: `PUT /api/v1/settings`
- **描述**: 更新系统配置项（可部分更新）
- **请求头**: `Authorization: Bearer <token>`
- **请求体**:

```json
{
  "totalSpots": "integer, 选填, 正整数, 车位总数",
  "monthlyRate": "number, 选填, 正数, 月租费率(元/月)",
  "tempFirstHourRate": "number, 选填, 正数, 临时首小时费率",
  "tempAddonHourRate": "number, 选填, 正数, 临时后续每小时费率",
  "freeDurationMinutes": "integer, 选填, 非负整数, 免费时长(分钟)"
}
```

- **成功响应** (`200`):

```json
{
  "code": 200,
  "message": "设置已保存",
  "data": {
    "totalSpots": 100,
    "monthlyRate": 200,
    "tempFirstHourRate": 5,
    "tempAddonHourRate": 3,
    "freeDurationMinutes": 15
  }
}
```

- **错误码**:

| 错误码 | 含义 |
|--------|------|
| 400 | 参数类型错误 / 值不合法（如车位总数为负数） |

---

## 数据模型定义（JSON Schema 风格）

### Plate（车牌）

```json
{
  "id": "integer, auto-increment",
  "plateNumber": "string, 中国大陆车牌格式, unique",
  "ownerName": "string, max 50 chars",
  "phone": "string | null, 手机号格式",
  "vehicleType": "enum: monthly | temporary",
  "monthlyStart": "string (date) | null, 月租时必填",
  "monthlyEnd": "string (date) | null, 月租时必填",
  "remark": "string | null, max 200 chars",
  "createdAt": "string (datetime)",
  "updatedAt": "string (datetime)"
}
```

### Record（进出记录）

```json
{
  "id": "integer, auto-increment",
  "plateId": "integer | null, FK -> plate.id",
  "plateNumber": "string",
  "vehicleType": "enum: monthly | temporary | unregistered",
  "entryTime": "string (datetime), required",
  "exitTime": "string (datetime) | null",
  "durationMinutes": "integer | null, 计算字段",
  "fee": "number, default 0",
  "status": "enum: in | out",
  "createdAt": "string (datetime)",
  "updatedAt": "string (datetime)"
}
```

### Setting（系统设置）

```json
{
  "totalSpots": "integer, min 1",
  "monthlyRate": "number, min 0",
  "tempFirstHourRate": "number, min 0",
  "tempAddonHourRate": "number, min 0",
  "freeDurationMinutes": "integer, min 0"
}
```

### Admin（管理员）

```json
{
  "id": "integer, auto-increment",
  "username": "string, unique",
  "passwordHash": "string, bcrypt hash",
  "forceChangePassword": "boolean",
  "createdAt": "string (datetime)",
  "updatedAt": "string (datetime)"
}
```

---

## 接口与 PRD 用户故事覆盖矩阵

| 用户故事 | API 接口 |
|----------|----------|
| US-01 录入业主车牌并标记类型 | `POST /plates` |
| US-02 修改/删除车牌信息 | `PUT /plates/:id`, `DELETE /plates/:id` |
| US-03 按车牌号或业主姓名搜索 | `GET /plates?keyword=` |
| US-04 记录车辆进场时间 | `POST /records` |
| US-05 记录出场时间并自动计算时长 | `PUT /records/:id/exit` |
| US-06 按条件筛选进出记录 | `GET /records?startDate=&endDate=&plateNumber=&vehicleType=&status=` |
| US-07 导出进出记录为 CSV | `GET /records/export?...` |
| US-08 查看实时车位占用率 | `GET /stats/parking-overview` |
| US-09 查看高峰时段分析 | `GET /stats/peak-hours` |
| US-10 查看月租收入统计 | `GET /stats/revenue` |
| US-11 配置车位总数 | `PUT /settings` { totalSpots } |
| US-12 配置收费标准 | `PUT /settings` { monthlyRate, tempFirstHourRate, ... } |
| US-13 管理员登录与退出 | `POST /auth/login`, 前端清除 Token |
