# 车牌管理系统 - 部署方案与运维手册

**版本**: 0.2.0
**日期**: 2026-04-05
**作者**: 小虾米（运维工程师）

---

## 1. 部署架构

### 1.1 架构拓扑

```
管理员浏览器
    |
    v  HTTP :80
+------------------+
| vpm-frontend     |
| Nginx :80        |
| - /       --> 前端静态资源 (Vue SPA)          |
| - /api/*  --> 反向代理到 backend:3000          |
| - /assets --> 长缓存静态资源                   |
+------------------+
         |
         v  /api/*
+------------------+
| vpm-backend      |
| FastAPI/Uvicorn  |
| :3000            |
| - JWT 鉴权       |
| - REST API       |
+------------------+
         |
         v  PostgreSQL 协议
+------------------+
| vpm-postgres     |
| PostgreSQL 16    |
| :5432            |
+------------------+
         |
         v
+------------------+
| Docker Volume    |
| postgres-data    |
| /var/lib/postgre |
| sql/data         |
+------------------+
```

### 1.2 服务清单

| 服务 | 容器名 | 镜像 | 端口 | 说明 |
|------|--------|------|------|------|
| postgres | vpm-postgres | postgres:16-alpine | 5432 (内部) | PostgreSQL 数据库 |
| backend | vpm-backend | 自建 (python:3.11-slim) | 3000 (内部) | FastAPI + Uvicorn API 服务 |
| frontend | vpm-frontend | 自建 (nginx:alpine) | 80:80 | 前端静态资源 + Nginx 反向代理 |

### 1.3 数据持久化

| 卷名 | 容器内路径 | 用途 |
|------|-----------|------|
| postgres-data | /var/lib/postgresql/data | PostgreSQL 数据文件 |

---

## 2. 一键启动

### 2.1 使用 deploy.sh（推荐）

项目根目录提供了 `deploy.sh` 一键部署脚本，自动完成环境初始化、构建、启动和健康检查。

```bash
# 1. 克隆项目
git clone <repo-url>
cd 002vehicle-plate-management

# 2. 一键部署（自动初始化 .env、生成 JWT_SECRET、构建并启动）
./deploy.sh

# 3. 其他常用命令
./deploy.sh status    # 查看服务状态
./deploy.sh logs      # 查看实时日志
./deploy.sh restart   # 重启服务
./deploy.sh stop      # 停止服务
./deploy.sh backup    # 备份数据库到 backups/
./deploy.sh help      # 显示帮助信息
```

脚本功能说明：
- 自动检测 `.env`，不存在则从 `.env.example` 复制
- 自动生成 `JWT_SECRET`（`openssl rand -hex 32`），替换占位符
- 检查 Docker 和 docker compose 可用性，检查 Docker daemon 运行状态
- 停止旧容器 -> 构建镜像 -> 启动服务 -> 轮询健康检查（最多 120 秒）
- 验证后端 `/api/v1/health` 和前端 80 端口，输出部署摘要

### 2.2 手动部署

如不使用脚本，可手动执行：

```bash
# 配置环境变量
cp .env.example .env
# 编辑 .env，将 JWT_SECRET 替换为随机字符串
# 生成命令: openssl rand -hex 32

# 构建并启动
docker compose up -d --build

# 查看服务状态
docker compose ps
```

### 2.3 访问系统

启动成功后，浏览器访问 http://localhost 即可。

默认管理员账号：
- 用户名：`admin`
- 密码：`admin123`（由 ADMIN_DEFAULT_PASSWORD 控制，仅首次启动生效）

---

## 3. 环境变量说明

| 变量名 | 必填 | 默认值 | 说明 |
|--------|------|--------|------|
| JWT_SECRET | 是 | - | JWT 签名密钥，必须用 `openssl rand -hex 32` 生成 |
| JWT_EXPIRES_IN | 否 | 24h | Token 有效期 |
| POSTGRES_DB | 否 | vehicle_plate_management | PostgreSQL 数据库名 |
| POSTGRES_USER | 否 | postgres | PostgreSQL 用户名 |
| POSTGRES_PASSWORD | 否 | postgres | PostgreSQL 密码（生产环境务必修改） |
| DATABASE_URL | 否 | postgresql+psycopg2://postgres:postgres@localhost:5432/vehicle_plate_management | 数据库连接串（docker-compose 中自动覆盖） |
| ADMIN_DEFAULT_PASSWORD | 否 | admin123 | 默认管理员初始密码（仅首次启动生效） |
| CORS_ORIGIN | 否 | http://localhost | CORS 允许来源（docker-compose 已内置，一般无需修改） |

> 安全提示：`.env` 文件包含敏感信息，已在 `.gitignore` 中排除，不会被提交到代码仓库。

---

## 4. 部署验证记录

### 4.1 部署信息

| 字段 | 内容 |
|------|------|
| 部署时间 | 2026-04-05 11:35 CST |
| 部署版本 | v0.2.0 |
| 目标环境 | 本地开发验证 (macOS / OrbStack) |
| 操作人 | devops-engineer |
| 部署方式 | docker-compose |
| 部署状态 | 成功 |

### 4.2 服务启动验证

| 服务 | 健康检查 | 状态 |
|------|----------|------|
| postgres | pg_isready 通过 | healthy |
| backend | GET /api/v1/health -> 200 {"status":"ok"} | healthy |
| frontend | Nginx 80 端口响应 200 OK | healthy |

### 4.3 功能验证

| 验证项 | 结果 |
|--------|------|
| 管理员登录 POST /api/v1/auth/login | 200, token 正常返回 |
| 车牌列表 GET /api/v1/plates | 200, 数据正常 |
| 前端页面访问 GET / | 200, HTML 正常返回 |

### 4.4 构建镜像

| 镜像 | 基础镜像 | 构建状态 |
|------|----------|----------|
| 002vehicle-plate-management-backend | python:3.11-slim | 成功 |
| 002vehicle-plate-management-frontend | node:20-alpine + nginx:alpine | 成功 |
| postgres | postgres:16-alpine (官方镜像) | 拉取成功 |

---

## 5. 常见运维操作

### 5.1 查看日志

```bash
# 查看所有服务日志
docker compose logs

# 跟踪实时日志
docker compose logs -f

# 只看后端日志
docker compose logs backend

# 只看前端日志
docker compose logs frontend

# 只看数据库日志
docker compose logs postgres

# 查看最近 100 行
docker compose logs --tail 100
```

### 5.2 重启服务

```bash
# 重启所有服务
docker compose restart

# 只重启后端
docker compose restart backend

# 只重启前端
docker compose restart frontend

# 只重启数据库
docker compose restart postgres
```

### 5.3 更新部署

```bash
# 拉取最新代码后重新构建并启动
docker compose up -d --build

# 仅重建后端
docker compose up -d --build backend

# 仅重建前端
docker compose up -d --build frontend
```

### 5.4 停止服务

```bash
# 停止所有服务（保留数据）
docker compose down

# 停止并删除数据卷（慎用！会丢失所有数据）
docker compose down -v
```

### 5.5 进入容器调试

```bash
# 进入后端容器
docker compose exec backend bash

# 进入前端容器
docker compose exec frontend sh

# 进入数据库容器
docker compose exec postgres psql -U postgres -d vehicle_plate_management
```

### 5.6 查看资源占用

```bash
docker compose stats
```

---

## 6. 数据备份方案

### 6.1 手动备份

```bash
# 使用 pg_dump 备份数据库
docker compose exec postgres pg_dump -U postgres vehicle_plate_management > backup_$(date +%Y%m%d).sql
```

### 6.2 定时自动备份（推荐）

在宿主机添加 crontab：

```bash
# 每天凌晨 3 点自动备份，保留最近 30 天
# 编辑 crontab: crontab -e
0 3 * * * docker compose -f /path/to/002vehicle-plate-management/docker-compose.yml exec -T postgres pg_dump -U postgres vehicle_plate_management | gzip > /path/to/backups/backup_$(date +\%Y\%m\%d).sql.gz && find /path/to/backups -name "backup_*.sql.gz" -mtime +30 -delete
```

### 6.3 数据恢复

```bash
# 1. 停止后端服务
docker compose stop backend

# 2. 恢复数据库
cat backup_20260405.sql | docker compose exec -T postgres psql -U postgres -d vehicle_plate_management

# 3. 重启后端
docker compose start backend
```

---

## 7. 健康检查

| 服务 | 检查方式 | 间隔 | 超时 | 重试 |
|------|----------|------|------|------|
| postgres | `pg_isready -U postgres -d vehicle_plate_management` | 15s | 5s | 5次 |
| backend | `python -c "import urllib.request; urllib.request.urlopen('http://localhost:3000/api/v1/health')"` | 15s | 5s | 3次 |
| frontend | `wget -qO- http://127.0.0.1/` | 15s | 5s | 3次 |

```bash
# 手动检查服务健康状态
docker compose ps
# STATUS 列显示 "healthy" 表示服务正常
```

---

## 8. 异常排查

| 现象 | 可能原因 | 排查步骤 |
|------|----------|----------|
| 容器启动失败 | .env 未配置 | 检查项目根目录是否存在 .env 文件，JWT_SECRET 是否已设置 |
| API 返回 502 | 后端未就绪 | `docker compose logs backend` 查看后端日志 |
| 页面空白 | 前端构建失败 | `docker compose logs frontend` 查看构建日志 |
| 数据库连接失败 | postgres 未就绪 | `docker compose logs postgres` 确认数据库已启动，检查 POSTGRES_PASSWORD 是否一致 |
| 登录提示过期 | JWT_SECRET 变更 | 重建容器后 JWT_SECRET 变化会导致旧 Token 失效，重新登录即可 |
| backend 重启循环 | 数据库连接被拒 | 确认 depends_on condition: service_healthy 生效，postgres 先于 backend 启动 |

---

## 9. 回滚方案

```bash
# 回滚到指定版本
git checkout <target-tag>
docker compose up -d --build

# 查看可用版本标签
git tag -l
```

回滚条件：
- 服务健康检查连续失败超过 3 次
- 核心功能（登录、进出登记）不可用
- 数据异常且无法快速修复

回滚注意：
- v0.2.0 使用 PostgreSQL，v0.1.0 使用 SQLite，跨版本回滚数据不兼容
- 如需从 v0.2.0 回滚到 v0.1.0，需先通过 pg_dump 导出数据再手动迁移

---

## 10. v0.2.0 变更记录

v0.2.0 相比 v0.1.0 的主要变更：

| 项目 | v0.1.0 | v0.2.0 |
|------|--------|--------|
| 后端框架 | Node.js / Express | Python / FastAPI |
| 数据库 | SQLite (文件) | PostgreSQL 16 |
| 数据持久化 | Docker Volume (backend-data) | Docker Volume (postgres-data) |
| 后端镜像 | node:20-alpine | python:3.11-slim |
| 健康检查 | wget /api/v1/settings | python urllib /api/v1/health |
| 服务数量 | 2 (backend + frontend) | 3 (postgres + backend + frontend) |
| 新增环境变量 | - | POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD |
