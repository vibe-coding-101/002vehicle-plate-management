# 车牌管理系统 - 系统架构文档 v0.3.0

**版本**: 0.3.0
**日期**: 2026-04-05
**作者**: 小虾米（软件架构师）
**基于**: v0.2.0 架构升级

---

## 变更摘要（v0.2.0 -> v0.3.0）

| 变更项 | 说明 |
|--------|------|
| Python 包管理 | 从 requirements.txt 迁移到 uv + pyproject.toml |
| 用户体系 | admin 表扩展为 users 表，新增角色（admin/user）和多用户支持 |
| 菜单结构 | 账号设置独立，新增用户管理菜单（仅管理员） |
| 车牌管理 | 移除 vehicle_type 和 monthly_start，新增 parking_spot；取消分页 |
| 鉴权体系 | JWT token 包含 role 字段，新增基于角色的接口级鉴权中间件 |

---

## 1. 技术栈选型

| 层级 | 技术 | 版本 | 选型理由 |
|------|------|------|----------|
| 前端框架 | Vue 3 + Composition API | 3.x | 延续 v0.2.0 选型，响应式系统适合实时数据场景 |
| UI 组件库 | Element Plus | latest | 延续 v0.2.0 选型，表单、表格、弹窗组件成熟 |
| HTTP 客户端 | Axios | latest | 拦截器统一处理鉴权 Token 和错误提示 |
| 路由 | Vue Router 4 | 4.x | 路由守卫实现基于角色的菜单和页面访问控制 |
| 状态管理 | Pinia | latest | 管理全局用户状态（含角色信息）和登录状态 |
| 后端框架 | Python + FastAPI | 3.11+ / 0.100+ | 延续 v0.2.0 选型；自动生成 OpenAPI 文档，Pydantic 校验强类型 |
| 包管理 | uv | latest | 比 pip 快 10-100x，原生支持 pyproject.toml，锁文件可复现构建 |
| ORM | SQLAlchemy | 2.x | 延续 v0.2.0 选型，声明式映射 + 类型提示友好 |
| 数据库 | PostgreSQL | 15+ | 延续 v0.2.0 选型，多用户并发场景下优于 SQLite |
| 认证 | PyJWT | 2.x | v0.3.0 token 新增 role 字段，无状态鉴权 |
| 密码加密 | pbkdf2_sha256（内置） | - | 延续 v0.2.0 实现，无外部依赖 |
| 参数校验 | Pydantic | 2.x | FastAPI 内置，替代 express-validator |
| 部署 | Docker + docker-compose | - | 延续 v0.2.0 选型 |

### 技术栈变更说明

**为什么从 requirements.txt 迁移到 uv + pyproject.toml**：
- uv 安装速度比 pip 快 10-100 倍，开发体验显著提升
- pyproject.toml 是 Python 社区标准化项目配置（PEP 621），统一管理依赖、元数据、脚本入口
- uv.lock 锁文件确保团队和 CI/CD 环境依赖一致性
- uv 支持 `uv run` 直接运行脚本和项目，无需手动激活虚拟环境

**为什么扩展 admin 表为 users 表而非另建表**：
- v0.2.0 的 admin 表仅支持单管理员，字段结构（username, password_hash, force_change_pwd）与用户表需求高度重合
- 直接重命名并扩展字段（新增 role），数据迁移最简单：一条 ALTER TABLE + UPDATE 即可
- 避免 Admin 和 User 两张表的 JOIN 查询和外键迁移复杂度

---

## 2. 系统架构图

### 2.1 整体架构

```mermaid
flowchart TD
    subgraph Browser["浏览器 (SPA)"]
        Vue["Vue 3 App"]
        Router["Vue Router\n(角色路由守卫)"]
        Store["Pinia Store\n(含角色信息)"]
    end

    subgraph Docker["Docker Container"]
        subgraph Backend["后端服务 (FastAPI)"]
            API["REST API\n(uv run uvicorn)"]
            AuthMW["角色鉴权中间件\n(require_admin / require_user)"]
            Validator["Pydantic 校验"]
            Services["业务逻辑层"]
        end
        DB["PostgreSQL"]
    end

    Vue -->|"HTTP Request\nJWT (含 role)"| API
    API --> AuthMW
    AuthMW --> Validator
    Validator --> Services
    Services --> DB
    API -->|"JSON Response"| Vue
```

### 2.2 认证与鉴权数据流

```mermaid
sequenceDiagram
    participant U as 用户
    participant V as Vue App
    participant F as FastAPI
    participant MW as 角色鉴权中间件
    participant DB as PostgreSQL

    U->>V: 登录
    V->>F: POST /api/v1/auth/login
    F->>DB: 查询 users 表
    DB-->>F: 用户信息（含 role）
    F-->>V: JWT Token {id, username, role}
    V->>V: 存储到 Pinia + localStorage

    U->>V: 访问用户管理页面
    V->>V: 路由守卫检查 role === admin
    V->>F: GET /api/v1/users (Bearer Token)
    F->>MW: 解析 token，检查 role
    MW-->>F: role=admin, 放行
    F->>DB: 查询用户列表
    DB-->>F: 用户数据
    F-->>V: JSON Response
```

---

## 3. 模块划分

### 3.1 后端模块

| 模块 | 路径 | 职责 | 对外接口 | 依赖模块 |
|------|------|------|----------|----------|
| 认证模块 | `api/auth.py` | 登录（返回含 role 的 token）、改密、获取当前用户 | `POST /auth/login`, `PUT /auth/password`, `GET /auth/me` | users 模型、安全模块 |
| 用户管理模块 | `api/users.py` | **新增** 用户 CRUD（仅管理员） | `POST /users`, `GET /users`, `PUT /users/:id/role`, `PUT /users/:id/password` | users 模型、安全模块、管理员鉴权 |
| 车牌管理模块 | `api/plates.py` | 车牌 CRUD + 搜索（取消分页，新增排序） | `GET/POST/PUT/DELETE /plates`, `GET /plates/search` | plate 模型、认证模块 |
| 进出记录模块 | `api/records.py` | 进出登记、出场登记、查询筛选、导出 | `GET/POST/PUT /records`, `GET /records/export` | record 模型、认证模块、车牌模块 |
| 统计模块 | `api/stats.py` | 车位概览、高峰分析、收入统计 | `GET /stats/*` | 认证模块 |
| 系统设置模块 | `api/settings.py` | 配置读写 | `GET/PUT /settings` | 认证模块、管理员鉴权 |
| 角色鉴权中间件 | `dependencies/auth.py` | JWT 解析 + 角色检查 | `require_admin`, `require_user` 依赖注入 | 安全模块 |
| 数据访问层 | `db/` | 数据库连接、初始化、迁移 | - | SQLAlchemy |
| 安全模块 | `core/security.py` | 密码哈希、JWT 构建/解析 | - | config |

### 3.2 前端模块

| 模块 | 路径 | 职责 |
|------|------|------|
| 登录模块 | `views/Login.vue` | 登录、首次登录改密 |
| 统计看板 | `views/Dashboard.vue` | 实时车位概览、图表 |
| 车牌管理 | `views/Plates.vue` | 车牌 CRUD、搜索、排序（无分页） |
| 进出记录 | `views/Records.vue` | 进出登记、筛选、导出 |
| 系统设置 | `views/Settings.vue` | 车位总数、收费标准 |
| **账号设置** | `views/Account.vue` | **新增** 修改密码（从系统设置独立） |
| **用户管理** | `views/Users.vue` | **新增** 用户列表、角色管理（仅管理员） |
| 布局组件 | `views/Layout.vue` | 侧边导航（基于角色动态渲染菜单）+ 顶部栏 |
| API 封装 | `api/` | Axios 实例、各模块 API |
| 全局状态 | `stores/` | 用户信息（含角色）、系统配置 |

### 3.3 前端菜单结构变更

```
v0.2.0 菜单:                       v0.3.0 菜单:
  统计看板                            统计看板
  车牌管理                            车牌管理
  进出记录                            进出记录
  系统设置                            系统设置（仅管理员）
    - 车位总数                           - 车位总数
    - 收费标准                           - 收费标准
    - 修改密码                        账号设置（所有用户）
                                       - 修改密码
                                     用户管理（仅管理员）
                                       - 用户列表
                                       - 角色管理
```

### 3.4 角色权限说明

| 角色 | 可访问模块 | 说明 |
|------|-----------|------|
| admin（管理员） | 全部模块 | 包含用户管理、系统设置 |
| user（普通用户） | 统计看板、车牌管理、进出记录、账号设置 | 无法访问用户管理和系统设置 |

---

## 4. 数据模型

### 4.1 ER 图

```mermaid
erDiagram
    USERS {
        integer id PK
        string username UK
        string password_hash
        string role
        boolean force_change_password
        datetime created_at
        datetime updated_at
    }

    PLATE {
        integer id PK
        string plate_number UK
        string owner_name
        string phone
        string parking_spot
        date monthly_end
        string remark
        datetime created_at
        datetime updated_at
    }

    RECORD {
        integer id PK
        integer plate_id FK
        string plate_number
        string vehicle_type
        datetime entry_time
        datetime exit_time
        integer duration_minutes
        decimal fee
        string status
        datetime created_at
        datetime updated_at
    }

    SETTING {
        integer id PK
        string key UK
        string value
        string description
        datetime updated_at
    }

    PLATE ||--o{ RECORD : "has"
```

### 4.2 表结构设计

#### users 表（替代原 admin 表）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | SERIAL | PRIMARY KEY | 主键 |
| username | VARCHAR(64) | NOT NULL, UNIQUE | 用户名 |
| password_hash | VARCHAR(255) | NOT NULL | pbkdf2_sha256 加密后的密码 |
| role | VARCHAR(16) | NOT NULL, DEFAULT 'user' | 角色：admin / user |
| force_change_password | BOOLEAN | NOT NULL, DEFAULT false | 是否需要强制修改密码 |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | 创建时间 |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | 更新时间 |

**与 admin 表的差异**：
- 表名从 `admin` 变更为 `users`
- 新增 `role` 字段，支持 admin/user 两种角色
- `force_change_pwd` 重命名为 `force_change_password`（更明确的命名）
- 自增主键从 INTEGER 变更为 SERIAL（PostgreSQL 标准做法）

#### plate 表（车牌 - 变更）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | SERIAL | PRIMARY KEY | 主键 |
| plate_number | VARCHAR(32) | NOT NULL, UNIQUE | 车牌号 |
| owner_name | VARCHAR(128) | NOT NULL | 业主姓名 |
| phone | VARCHAR(32) | NULLABLE | 联系电话（11 位手机号） |
| parking_spot | VARCHAR(32) | NULLABLE | **新增** 车位号 |
| monthly_end | DATE | NULLABLE | 月租有效期截止日期 |
| remark | TEXT | NULLABLE | 备注 |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | 登记时间 |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | 更新时间 |

**与 v0.2.0 plate 表的差异**：
- **移除** `vehicle_type` 字段（不再区分月租/临时）
- **移除** `monthly_start` 字段（仅保留截止日期，起始日期无业务意义）
- **新增** `parking_spot` 字段（车位号）
- `phone` 新增前后端 11 位校验

#### record 表（进出记录 - 无变更）

延续 v0.2.0 结构，无字段变更。

#### setting 表（系统设置 - 无变更）

延续 v0.2.0 结构，无字段变更。

### 4.3 索引策略

| 表 | 索引字段 | 索引类型 | 理由 |
|----|----------|----------|------|
| users | username | UNIQUE | 登录查询 + 唯一性约束 |
| users | role | INDEX | 按角色筛选用户 |
| plate | plate_number | UNIQUE | 唯一性约束 + 搜索高频字段 |
| plate | owner_name | INDEX | 搜索字段 |
| plate | phone | INDEX | 搜索字段 |
| plate | parking_spot | INDEX | **新增** 搜索 + 排序字段 |
| plate | monthly_end | INDEX | **新增** 排序字段（按到期时间排序） |
| record | plate_number | INDEX | 进出场按车牌查询 |
| record | entry_time | INDEX | 按时间范围筛选 |
| record | status | INDEX | 按在场/离场状态筛选 |
| setting | key | UNIQUE | 配置键唯一 |

### 4.4 数据分层

- **热数据**：在场状态的进出记录（status='in'），统计看板轮询；系统设置；当前用户信息
- **温数据**：近 30 天的进出记录，日常查询和导出；全部车牌数据（全量返回，无分页）
- **冷数据**：30 天以上的进出记录，查询频率低但需保留

> v0.3.0 取消车牌分页后，车牌表全量数据直接加载到前端。车牌数据量级通常在数百到数千条，前端内存和渲染性能可承受。如后续数据量增长到万级，需重新引入分页或虚拟滚动。

---

## 5. 数据迁移方案

### 5.1 admin 表 -> users 表迁移

```sql
-- Step 1: 创建 users 表
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(64) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(16) NOT NULL DEFAULT 'admin',
    force_change_password BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Step 2: 迁移数据
INSERT INTO users (id, username, password_hash, role, force_change_password, created_at, updated_at)
SELECT id, username, password_hash, 'admin', force_change_pwd, created_at, updated_at
FROM admin;

-- Step 3: 更新序列值
SELECT setval('users_id_seq', (SELECT MAX(id) FROM users));

-- Step 4: 删除旧表（确认迁移无误后）
DROP TABLE admin;
```

### 5.2 plate 表字段变更迁移

```sql
-- Step 1: 新增 parking_spot 列
ALTER TABLE plate ADD COLUMN parking_spot VARCHAR(32);

-- Step 2: 新增索引
CREATE INDEX ix_plate_parking_spot ON plate(parking_spot);
CREATE INDEX ix_plate_monthly_end ON plate(monthly_end);

-- Step 3: 删除不再需要的列和索引
DROP INDEX IF EXISTS ix_plate_vehicle_type;
ALTER TABLE plate DROP COLUMN vehicle_type;
ALTER TABLE plate DROP COLUMN monthly_start;
```

### 5.3 迁移策略

- 使用 Alembic 管理数据库迁移脚本（推荐），或手动执行 SQL
- 迁移脚本放在 `src/backend/alembic/versions/` 目录
- 生产环境迁移前必须备份数据库
- 建议在低峰期执行迁移，预计耗时 < 1 分钟（数据量小）

---

## 6. uv 项目结构说明

### 6.1 pyproject.toml 结构

```toml
[project]
name = "vehicle-plate-management"
version = "0.3.0"
description = "车牌管理系统后端"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.100.0",
    "uvicorn[standard]>=0.23.0",
    "sqlalchemy>=2.0.0",
    "psycopg2-binary>=2.9.0",
    "pyjwt>=2.8.0",
    "pydantic>=2.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
    "httpx>=0.24.0",
]

[project.scripts]
serve = "uvicorn app.main:app --host 0.0.0.0 --port 3000"
```

### 6.2 后端目录结构（v0.3.0）

```
src/backend/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI 应用入口
│   ├── api/                     # API 路由层
│   │   ├── __init__.py
│   │   ├── router.py            # 路由注册
│   │   ├── auth.py              # 认证接口
│   │   ├── users.py             # 新增：用户管理接口
│   │   ├── plates.py            # 车牌管理接口（变更）
│   │   ├── records.py           # 进出记录接口
│   │   ├── settings.py          # 系统设置接口
│   │   ├── stats.py             # 统计接口
│   │   └── health.py            # 健康检查
│   ├── core/                    # 核心模块
│   │   ├── config.py            # 配置管理
│   │   ├── security.py          # 密码 + JWT
│   │   ├── exceptions.py        # 异常定义
│   │   ├── responses.py         # 统一响应格式
│   │   └── dates.py             # 日期工具
│   ├── db/                      # 数据库层
│   │   ├── base.py              # SQLAlchemy Base
│   │   ├── session.py           # 数据库连接
│   │   └── init_db.py           # 初始化 + 种子数据
│   ├── dependencies/            # FastAPI 依赖注入
│   │   └── auth.py              # 鉴权依赖（变更：新增角色检查）
│   ├── middleware/              # 中间件
│   │   └── login_limiter.py     # 登录限流
│   ├── models/                  # SQLAlchemy 模型
│   │   ├── __init__.py
│   │   ├── user.py              # 新增（替代 admin.py）
│   │   ├── plate.py             # 变更（字段调整）
│   │   ├── record.py            # 无变更
│   │   └── setting.py           # 无变更
│   ├── schemas/                 # Pydantic 请求/响应模型
│   │   ├── auth.py              # 变更（新增 role）
│   │   ├── users.py             # 新增
│   │   ├── plates.py            # 变更（字段调整）
│   │   └── records.py           # 无变更
│   ├── services/                # 业务逻辑层
│   │   ├── auth_service.py      # 变更（token 含 role）
│   │   ├── users_service.py     # 新增
│   │   ├── plates_service.py    # 变更（取消分页、新增排序）
│   │   ├── records_service.py
│   │   ├── settings_service.py
│   │   └── stats_service.py
│   └── utils/                   # 工具函数
│       └── fee.py               # 费用计算
├── tests/                       # 测试
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_users.py            # 新增
│   ├── test_plates.py           # 变更
│   ├── test_records.py
│   ├── test_settings.py
│   ├── test_stats.py
│   └── test_fee.py
├── pyproject.toml               # uv 项目配置（替代 requirements.txt）
├── uv.lock                      # 锁文件（自动生成）
└── .env                         # 环境变量
```

### 6.3 常用 uv 命令

```bash
# 安装依赖
uv sync

# 运行开发服务器
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 3000

# 运行测试
uv run pytest

# 添加新依赖
uv add <package-name>

# 添加开发依赖
uv add --dev <package-name>
```

---

## 7. 部署拓扑

### 7.1 部署模式

单体部署：前端静态资源 + FastAPI + PostgreSQL 打包为 Docker 镜像。

### 7.2 Docker 架构

```mermaid
flowchart TD
    subgraph Host["宿主机"]
        subgraph Compose["docker-compose"]
            subgraph AppContainer["App Container"]
                Nginx["Nginx :80"]
                FastAPI["FastAPI\n(uv run uvicorn) :3000"]
            end
            subgraph DBContainer["DB Container"]
                PG["PostgreSQL :5432"]
                PGData["PG Data Volume"]
            end
        end
    end

    User["用户浏览器"] -->|"HTTP :80"| Nginx
    Nginx -->|"静态文件"| Frontend["前端资源"]
    Nginx -->|"/api/* 代理"| FastAPI
    FastAPI --> PG
    PG -.->|"持久化"| PGData
```

### 7.3 环境变量（变更）

| 变量 | 默认值 | 说明 | 变更 |
|------|--------|------|------|
| PORT | 3000 | FastAPI 监听端口 | - |
| JWT_SECRET | (必填) | JWT 签名密钥 | - |
| JWT_EXPIRES_IN | 24h | Token 有效期 | - |
| DATABASE_URL | postgresql+psycopg2://... | PostgreSQL 连接串 | - |
| ADMIN_DEFAULT_PASSWORD | admin123 | 默认管理员初始密码 | - |
| CORS_ORIGIN | http://localhost:5173 | 允许的前端来源 | - |

### 7.4 环境划分

| 环境 | 用途 | 说明 |
|------|------|------|
| 开发环境 | 本地开发 | Vite dev server (5173) + FastAPI (3000) + PostgreSQL (5432) |
| 生产环境 | Docker 部署 | Nginx (80) + FastAPI (3000) + PostgreSQL (5432)，docker-compose 编排 |

---

## 8. 非功能需求落地方案

### 8.1 性能目标

| 指标 | 目标 | 方案 |
|------|------|------|
| 首屏加载 | < 2s | Vite 生产构建 + Gzip |
| API 响应 | < 500ms | PostgreSQL 合理索引 + 查询优化 |
| 车牌全量查询 | < 200ms（1000 条以内） | 单表查询 + 索引覆盖排序字段 |
| 用户并发 | 支持 10+ 并发用户 | PostgreSQL 连接池 + FastAPI 异步 |

### 8.2 高可用策略

- Docker restart policy: `unless-stopped`
- PostgreSQL WAL 模式，数据每日备份
- FastAPI 异步处理，单进程可处理数百并发连接

### 8.3 安全基线

| 措施 | 说明 |
|------|------|
| HTTPS | 生产环境 Nginx 配置 SSL |
| 密码存储 | pbkdf2_sha256，600000 次迭代 |
| 接口鉴权 | JWT Bearer Token，所有接口（除 login）需鉴权 |
| 角色鉴权 | 中间件校验 token 中 role 字段，管理员接口限制 admin 角色 |
| XSS 防护 | Vue 模板自动转义 + 后端输入清洗 |
| SQL 注入 | SQLAlchemy ORM 参数化查询 |
| CORS | 生产环境仅允许同域请求 |
| 登录限流 | 延续 v0.2.0 的 login_limiter 中间件 |

---

## 9. 待确认项

- [待确认 1] 普通用户（role=user）是否可以访问统计看板？（当前设计：可以）
- [待确认 2] 用户管理中，管理员创建用户时的默认密码策略？（建议：随机生成或固定初始密码 + force_change_password=true）
- [待确认 3] parking_spot 字段是否需要唯一性约束？（建议：不加 UNIQUE，一个车位可能关联多个车牌，如家庭车位）
- [待确认 4] 车牌全量返回数据量超过多少条时需要重新引入分页？（建议阈值：5000 条）
- [待确认 5] record 表中 vehicle_type 字段是否保留？（当前保留，进出记录仍需区分车辆类型用于计费）
