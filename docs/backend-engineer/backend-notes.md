## 1. 环境要求

- Python >= 3.11
- 数据库：PostgreSQL（推荐 14+）或 SQLite（开发/测试）
- 依赖管理：uv（推荐）或 pip
- 其他依赖：见 `requirements.txt` 或 `pyproject.toml`

## 2. 本地启动

```bash
# 进入后端目录
cd src/backend

# 安装依赖（uv 方式）
uv sync

# 或使用 pip
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env，设置 JWT_SECRET（建议执行：openssl rand -hex 32）
# 编辑 .env，设置 DATABASE_URL（PostgreSQL 连接串）

# 启动服务
uvicorn app.main:app --reload --port 3000
```

服务启动后访问 `http://localhost:3000/api/v1`。

首次启动时数据库自动初始化：
- 创建所有表（不存在的表）
- 写入默认管理员账号（User 模型，role=admin）
- 写入默认系统设置

### 注意：已有表结构变更

Plate 表移除了 `vehicle_type`、`monthly_start` 字段，新增 `parking_spot` 字段。
`create_all` 不会修改已有表结构。开发阶段如遇字段缺失，需手动 ALTER TABLE 或重建数据库。

## 3. 目录说明

```
src/backend/
├── main.py                      # FastAPI 应用入口（含安全中间件）
├── requirements.txt             # pip 依赖清单
├── pyproject.toml               # uv 项目配置
├── .env.example                 # 环境变量示例
├── app/
│   ├── main.py                  # 应用创建、中间件注册、启动事件
│   ├── api/                     # 路由层
│   │   ├── router.py            # 路由汇总注册
│   │   ├── auth.py              # 认证路由
│   │   ├── users.py             # 用户管理路由（v0.3.0 新增）
│   │   ├── plates.py            # 车牌管理路由
│   │   ├── records.py           # 进出记录路由
│   │   ├── settings.py          # 系统设置路由
│   │   ├── stats.py             # 统计看板路由
│   │   └── health.py            # 健康检查
│   ├── core/                    # 核心模块
│   │   ├── config.py            # 配置管理（含启动校验）
│   │   ├── security.py          # JWT + 密码加密
│   │   ├── exceptions.py        # 异常处理
│   │   ├── responses.py         # 统一响应格式
│   │   └── dates.py             # 日期时间工具
│   ├── dependencies/
│   │   └── auth.py              # 鉴权依赖（require_admin / require_user / require_password_changed）
│   ├── models/                  # SQLAlchemy ORM 模型
│   │   ├── user.py              # 用户模型（v0.3.0 新增）
│   │   ├── admin.py             # 管理员模型（保留兼容）
│   │   ├── plate.py             # 车牌模型
│   │   ├── record.py            # 进出记录模型
│   │   └── setting.py           # 系统设置模型
│   ├── schemas/                 # Pydantic 请求/响应模型
│   │   ├── auth.py
│   │   ├── users.py             # 用户管理 Schema（v0.3.0 新增）
│   │   ├── plates.py
│   │   ├── records.py
│   │   └── settings.py          # 系统设置 Schema（v0.3.0 新增）
│   ├── services/                # 业务逻辑层
│   │   ├── auth_service.py
│   │   ├── users_service.py     # 用户管理服务（v0.3.0 新增）
│   │   ├── plates_service.py
│   │   ├── records_service.py
│   │   ├── settings_service.py
│   │   └── stats_service.py
│   ├── middleware/
│   │   └── login_limiter.py     # 登录失败限流
│   └── db/
│       ├── base.py              # DeclarativeBase
│       ├── session.py           # engine + Session 工厂
│       └── init_db.py           # 数据库初始化 + 种子数据
```

## 4. 环境变量说明

| 变量名 | 说明 | 示例 |
|--------|------|------|
| PORT | 服务端口 | 3000 |
| JWT_SECRET | JWT 签名密钥（必填，空值启动报错） | `openssl rand -hex 32` 生成 |
| JWT_EXPIRES_IN | Token 有效期 | 24h |
| DATABASE_URL | PostgreSQL 连接串 | postgresql://user:pass@localhost:5432/vehicle_plate_management |
| DB_PATH | SQLite 数据库文件路径（无 DATABASE_URL 时生效） | ./db/database.sqlite |
| ADMIN_DEFAULT_PASSWORD | 默认管理员初始密码 | admin123 |
| CORS_ORIGIN | 允许的前端跨域地址 | http://localhost:5173 |
| NODE_ENV | 运行环境 | development |

## 5. 默认账号

- 用户名：`admin`
- 密码：`admin123`（由 ADMIN_DEFAULT_PASSWORD 控制）
- 角色：`admin`
- force_change_password：`false`（种子 admin 不强制改密）

## 6. 已实现接口清单

### 认证模块
| 接口 | 方法 | 说明 | 状态 |
|------|------|------|------|
| /api/v1/auth/login | POST | 用户登录（返回 token + role） | 已完成 |
| /api/v1/auth/me | GET | 获取当前用户信息（含 role） | 已完成 |
| /api/v1/auth/password | PUT | 修改密码 | 已完成 |

### 用户管理（v0.3.0 新增）
| 接口 | 方法 | 说明 | 权限 | 状态 |
|------|------|------|------|------|
| /api/v1/users | POST | 创建用户 | admin | 已完成 |
| /api/v1/users | GET | 用户列表 | admin | 已完成 |
| /api/v1/users/:id/role | PUT | 修改用户角色 | admin | 已完成 |
| /api/v1/users/:id/password | PUT | 重置用户密码 | admin | 已完成 |

### 车牌管理（v0.3.0 更新）
| 接口 | 方法 | 说明 | 状态 |
|------|------|------|------|
| /api/v1/plates | GET | 车牌列表（全量返回，支持多字段搜索+排序） | 已完成 |
| /api/v1/plates/:id | GET | 获取车牌详情 | 已完成 |
| /api/v1/plates | POST | 新增车牌 | 已完成 |
| /api/v1/plates/:id | PUT | 编辑车牌 | 已完成 |
| /api/v1/plates/:id | DELETE | 删除车牌 | 已完成 |
| /api/v1/plates/search | GET | 搜索车牌（自动补全） | 已完成 |

### 进出记录
| 接口 | 方法 | 说明 | 状态 |
|------|------|------|------|
| /api/v1/records | GET | 获取进出记录列表 | 已完成 |
| /api/v1/records | POST | 登记进场 | 已完成 |
| /api/v1/records/:id/exit | PUT | 登记出场 | 已完成 |
| /api/v1/records/export | GET | 导出进出记录 CSV | 已完成 |
| /api/v1/records/check-in | GET | 检查车牌在场状态 | 已完成 |

### 统计看板
| 接口 | 方法 | 说明 | 状态 |
|------|------|------|------|
| /api/v1/stats/parking-overview | GET | 实时车位概览 | 已完成 |
| /api/v1/stats/peak-hours | GET | 高峰时段分析 | 已完成 |
| /api/v1/stats/revenue | GET | 收入统计 | 已完成 |

### 系统设置（v0.3.0 更新：增加 admin 权限校验）
| 接口 | 方法 | 说明 | 状态 |
|------|------|------|------|
| /api/v1/settings | GET | 获取系统设置 | 已完成 |
| /api/v1/settings | PUT | 更新系统设置（Pydantic Schema） | 已完成 |

## 7. 安全措施落地情况

| 措施 | 状态 | 说明 |
|------|------|------|
| SQLAlchemy ORM（防 SQL 注入） | 已落实 | 所有查询通过 ORM 执行 |
| JWT Secret 启动校验 | 已落实 | 空值时启动报错（validate_settings） |
| 登录限流 | 已落实 | 同一用户连续失败 5 次锁定 15 分钟 |
| 强制改密拦截 | 已落实 | force_change_password=True 时拦截业务接口 |
| 角色权限控制 | 已落实 | require_admin / require_user 依赖 |
| 安全响应头 | 已落实 | X-Content-Type-Options / X-Frame-Options / Cache-Control |
| 请求体大小限制 | 已落实 | 1MB 限制中间件 |
| CORS 配置 | 已落实 | 默认仅允许 localhost:5173 |
| 全局错误处理 | 已落实 | 500 仅返回"服务器内部错误"，不泄露栈信息 |
| 密码加密存储 | 已落实 | PBKDF2-SHA256，600k iterations |
| 车牌号格式校验 | 已落实 | 正则匹配蓝牌(7位)和绿牌(8位) |
| 手机号格式校验 | 已落实 | 正则 ^1[3-9]\d{9}$（v0.3.0 新增） |

## 8. 费用计算规则

1. 月租车辆：fee = 0
2. 停留时长 <= 免费时长（默认 15 分钟）：fee = 0
3. 临时/未登记车辆：
   - 首小时：temp_first_hour_rate（默认 5 元）
   - 后续每小时：temp_addon_hour_rate（默认 3 元），不足 1 小时按 1 小时计

## 9. 变更记录

- [2026-04-02] [新增] 完成全部 API 接口实现，从 Node.js/Express 迁移至 Python FastAPI
- [2026-04-05] [修复] SQLite datetime 时区丢失问题
- [2026-04-05] [修复] 登录接口 forceChangePassword 和中间件拦截
- [2026-04-05] [重构] v0.3.0 后端变更：
  - 新增 User 模型（含 role 字段），替代 Admin 模型
  - 认证模块更新：token 包含 role，login 返回 role 字段
  - 新增用户管理模块：创建用户、用户列表、修改角色、重置密码
  - 车牌模型变更：移除 vehicle_type/monthly_start，新增 parking_spot
  - 车牌列表改为全量返回，支持多字段搜索和排序
  - 新增手机号 11 位格式校验
  - 系统设置增加 admin 权限校验，使用 Pydantic Schema
  - 新增安全响应头中间件和请求体大小限制中间件
  - JWT_SECRET 启动校验（空值报错）
  - 新增 pyproject.toml 支持 uv 框架
