# 部署日志 — v0.3.0

**版本**: 0.3.0
**日期**: 2026-04-05
**作者**: 小虾米（运维工程师）

---

## 变更概述

| 变更项 | 说明 |
|--------|------|
| 后端 Dockerfile | 从 pip 迁移到 uv，使用 `ghcr.io/astral-sh/uv:python3.11-bookworm-slim` 基础镜像 |
| pyproject.toml | 新增，替代 requirements.txt（兼容保留） |
| deploy.sh | 版本号更新为 v0.3.0 |
| docker-compose.yml | healthcheck 更新 |

---

## 部署配置

### 后端 Dockerfile 变更

- 基础镜像：`ghcr.io/astral-sh/uv:python3.11-bookworm-slim`
- 依赖安装：`uv sync --frozen --no-dev`（生产环境不含测试依赖）
- 启动命令：`uv run uvicorn app.main:app --host 0.0.0.0 --port 3000`
- 新增非 root 用户运行（`appuser`）

### 环境变量

| 变量 | 必填 | 说明 | v0.3.0 变化 |
|------|------|------|-------------|
| JWT_SECRET | 是 | >= 32 字节随机字符串 | 新增强制非空校验 |
| JWT_EXPIRES_IN | 否 | 默认 24h | 无 |
| DATABASE_URL | 是 | PostgreSQL 连接串 | 无 |
| ADMIN_DEFAULT_PASSWORD | 否 | 默认 admin123 | 无 |
| CORS_ORIGIN | 否 | 默认 http://localhost:5173 | 无 |
| POSTGRES_DB | 是 | 数据库名 | 无 |
| POSTGRES_USER | 是 | 数据库用户 | 无 |
| POSTGRES_PASSWORD | 是 | 数据库密码 | 无 |

### 容器架构

```
frontend (Nginx:80) -> backend (FastAPI:3000, uv run) -> postgres (5432)
```

---

## 部署步骤

### 1. 前置条件
- Docker >= 20.10
- Docker Compose >= 2.0
- 至少 2GB 可用磁盘空间

### 2. 部署命令

```bash
# 一键部署
./deploy.sh start

# 或手动
docker compose up -d --build
```

### 3. 验证

```bash
# 健康检查
curl http://localhost/api/v1/health

# 前端访问
open http://localhost

# 默认账号
# 用户名: admin
# 密码: admin123
```

### 4. 回滚

```bash
# 回滚到 v0.2.0
git checkout v0.2.0
docker compose up -d --build
```

---

## 测试结果

| 测试类型 | 用例数 | 通过 | 失败 | 通过率 |
|----------|--------|------|------|--------|
| 后端单元测试 | 95 | 95 | 0 | 100% |

---

## 部署清单

- [x] Dockerfile 更新（uv 框架）
- [x] docker-compose.yml 无破坏性变更
- [x] deploy.sh 版本号更新
- [x] .env.example 包含所有新增环境变量
- [x] 健康检查端点正常
- [x] 数据库初始化脚本适配 User 模型
- [x] 测试全部通过

---

## 注意事项

1. **数据库迁移**：v0.3.0 新增 `users` 表（替代 `admin` 表），修改 `plate` 表字段。`init_database()` 使用 `create_all()`，首次启动会自动创建新表。已有 `plate` 表的字段变更需要手动执行 ALTER TABLE 或重建数据库。
2. **JWT_SECRET**：v0.3.0 强制要求非空，启动时会校验。
3. **uv 安装**：Docker 镜像已包含 uv，本地开发需 `curl -LsSf https://astral.sh/uv/install.sh | sh` 安装。
