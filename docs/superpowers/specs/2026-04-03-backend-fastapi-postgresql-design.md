# 后端 FastAPI + PostgreSQL 迁移设计

**目标**

将当前 `Express + SQLite` 后端迁移为 `FastAPI + PostgreSQL + SQLAlchemy`，并保持前端使用的 `/api/v1` 接口路径、请求参数和响应结构不变。

**约束**

- 不改前端接口契约
- 不删除现有 Node.js 后端文件
- 使用 PostgreSQL 作为唯一数据库
- 数据访问使用 SQLAlchemy
- 保留 JWT 鉴权、登录限流、费用计算、健康检查和统计逻辑

**现状**

- 当前后端将业务逻辑和 SQL 直接写在 Express 路由中
- 当前数据库为 SQLite，初始化逻辑位于 `src/backend/db/init.js`
- 测试覆盖登录、车牌、进出记录、统计、设置等主流程
- 前端默认请求 `/api/v1`

**设计决策**

1. 使用兼容式重写

- 新后端直接替换为 Python 项目
- 接口路径保持 `/api/v1/*`
- 响应仍使用 `{ code, message, data }`

2. 使用分层结构

- `app/main.py`: FastAPI 应用入口
- `app/core/`: 配置、安全、异常处理
- `app/db/`: 数据库连接、会话、初始化
- `app/models/`: SQLAlchemy ORM 模型
- `app/schemas/`: 请求/响应模型
- `app/services/`: 业务逻辑
- `app/api/`: 路由层

3. 数据库采用启动初始化

- 启动时建表
- 启动时写入默认管理员和默认设置
- 测试环境允许重置数据库状态

**数据模型**

`admin`
- `id`
- `username`
- `password_hash`
- `force_change_pwd`
- `created_at`
- `updated_at`

`plate`
- `id`
- `plate_number`
- `owner_name`
- `phone`
- `vehicle_type`
- `monthly_start`
- `monthly_end`
- `remark`
- `created_at`
- `updated_at`

`record`
- `id`
- `plate_id`
- `plate_number`
- `vehicle_type`
- `entry_time`
- `exit_time`
- `duration_minutes`
- `fee`
- `status`
- `created_at`
- `updated_at`

`setting`
- `id`
- `key`
- `value`
- `description`
- `updated_at`

**兼容性要求**

- 保持现有接口 URL 与 HTTP 方法不变
- 保持 JSON 字段命名不变
- 保持分页、筛选、导出和统计接口的行为不变
- 保持鉴权头为 `Authorization: Bearer <token>`
- 保持登录成功返回 `token` 与 `expiresIn`

**测试策略**

- 用 `pytest` + `TestClient` 重建后端 API 测试
- 优先覆盖当前 Node 测试中的核心行为
- 单独保留费用计算单测
- 测试环境使用独立 PostgreSQL schema 或测试数据库

**部署调整**

- `docker-compose.yml` 增加 `postgres` 服务
- `backend` 改为 Python 镜像
- 使用环境变量传递 PostgreSQL 连接串
- 健康检查地址保持 `/api/v1/health`

**风险与处理**

- SQLite 与 PostgreSQL 的日期和字符串函数不同
  - 处理方式：在 service/ORM 查询中改为 Python 和 SQLAlchemy 表达
- 现有测试依赖直接改数据库
  - 处理方式：新增 Python 测试夹具统一建库和清库
- 路由直连 SQL 迁移量较大
  - 处理方式：按模块拆成 auth、plates、records、settings、stats 五个服务
