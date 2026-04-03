# 车牌管理系统 - 部署方案与运维手册

**版本**: 0.1.0
**日期**: 2026-04-02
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
| Express :3000    |
| - JWT 鉴权       |
| - REST API       |
+------------------+
         |
         v
+------------------+
| Docker Volume    |
| backend-data     |
| /app/db/         |
| database.sqlite  |
+------------------+
```

### 1.2 服务清单

| 服务 | 容器名 | 镜像 | 端口 | 说明 |
|------|--------|------|------|------|
| frontend | vpm-frontend | 自建 (nginx:alpine) | 80:80 | 前端静态资源 + Nginx 反向代理 |
| backend | vpm-backend | 自建 (node:20-alpine) | 3000 (内部) | Express API 服务 |

### 1.3 数据持久化

| 卷名 | 容器内路径 | 用途 |
|------|-----------|------|
| backend-data | /app/db | SQLite 数据库文件 |

---

## 2. 一键启动

### 2.1 首次部署

```bash
# 1. 克隆项目
git clone <repo-url>
cd 002vehicle-plate-management

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env，将 JWT_SECRET 替换为随机字符串
# 生成命令: openssl rand -hex 32

# 3. 一键启动
docker compose up -d --build

# 4. 查看服务状态
docker compose ps
```

### 2.2 访问系统

启动成功后，浏览器访问 http://localhost 即可。

默认管理员账号：
- 用户名：`admin`
- 密码：`admin123`
- 首次登录后强制修改密码

---

## 3. 环境变量说明

| 变量名 | 必填 | 默认值 | 说明 |
|--------|------|--------|------|
| JWT_SECRET | 是 | - | JWT 签名密钥，必须用 `openssl rand -hex 32` 生成 |
| JWT_EXPIRES_IN | 否 | 24h | Token 有效期 |
| DB_PATH | 否 | ./db/database.sqlite | SQLite 数据库文件路径 |
| ADMIN_DEFAULT_PASSWORD | 否 | admin123 | 默认管理员初始密码（仅首次启动生效） |
| CORS_ORIGIN | 否 | http://localhost | CORS 允许来源（docker-compose 已内置，一般无需修改） |

> 安全提示：`.env` 文件包含敏感信息，已在 `.gitignore` 中排除，不会被提交到代码仓库。

---

## 4. 常见运维操作

### 4.1 查看日志

```bash
# 查看所有服务日志
docker compose logs

# 跟踪实时日志
docker compose logs -f

# 只看后端日志
docker compose logs backend

# 只看前端日志
docker compose logs frontend

# 查看最近 100 行
docker compose logs --tail 100
```

### 4.2 重启服务

```bash
# 重启所有服务
docker compose restart

# 只重启后端
docker compose restart backend

# 只重启前端
docker compose restart frontend
```

### 4.3 更新部署

```bash
# 拉取最新代码后重新构建并启动
docker compose up -d --build

# 仅重建后端
docker compose up -d --build backend

# 仅重建前端
docker compose up -d --build frontend
```

### 4.4 停止服务

```bash
# 停止所有服务（保留数据）
docker compose down

# 停止并删除数据卷（慎用！会丢失所有数据）
docker compose down -v
```

### 4.5 进入容器调试

```bash
# 进入后端容器
docker compose exec backend sh

# 进入前端容器
docker compose exec frontend sh
```

### 4.6 查看资源占用

```bash
docker compose stats
```

---

## 5. 数据备份方案

### 5.1 手动备份

```bash
# 查找数据卷在宿主机的路径
docker volume inspect 002vehicle-plate-management_backend-data

# 直接从容器复制数据库文件
docker compose exec backend cp /app/db/database.sqlite /tmp/backup.sqlite
docker compose cp backend:/tmp/backup.sqlite ./backup_$(date +%Y%m%d).sqlite
```

### 5.2 定时自动备份（推荐）

在宿主机添加 crontab：

```bash
# 每天凌晨 3 点自动备份，保留最近 30 天
# 编辑 crontab: crontab -e
0 3 * * * docker compose -f /path/to/002vehicle-plate-management/docker-compose.yml exec -T backend cp /app/db/database.sqlite /tmp/backup.sqlite && docker compose -f /path/to/002vehicle-plate-management/docker-compose.yml cp backend:/tmp/backup.sqlite /path/to/backups/backup_$(date +\%Y\%m\%d).sqlite && find /path/to/backups -name "backup_*.sqlite" -mtime +30 -delete
```

### 5.3 数据恢复

```bash
# 1. 停止后端服务
docker compose stop backend

# 2. 将备份文件复制回容器
docker compose cp ./backup_20260402.sqlite backend:/app/db/database.sqlite

# 3. 重启后端
docker compose start backend
```

---

## 6. 健康检查

| 服务 | 检查方式 | 间隔 | 超时 | 重试 |
|------|----------|------|------|------|
| backend | `wget http://localhost:3000/api/v1/settings` | 15s | 5s | 3次 |
| frontend | `wget http://localhost/` | 15s | 5s | 3次 |

```bash
# 手动检查服务健康状态
docker compose ps
# STATUS 列显示 "healthy" 表示服务正常
```

---

## 7. 异常排查

| 现象 | 可能原因 | 排查步骤 |
|------|----------|----------|
| 容器启动失败 | .env 未配置 | 检查项目根目录是否存在 .env 文件，JWT_SECRET 是否已设置 |
| API 返回 502 | 后端未就绪 | `docker compose logs backend` 查看后端日志 |
| 页面空白 | 前端构建失败 | `docker compose logs frontend` 查看构建日志 |
| 数据库连接失败 | 数据卷权限问题 | `docker compose exec backend ls -la /app/db/` 检查目录权限 |
| 登录提示过期 | JWT_SECRET 变更 | 重建容器后 JWT_SECRET 变化会导致旧 Token 失效，重新登录即可 |

---

## 8. 回滚方案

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
