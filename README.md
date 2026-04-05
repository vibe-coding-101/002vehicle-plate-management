# 002vehicle-plate-management
车牌管理系统

## 当前技术栈

- Frontend: Vue + Element Plus
- Backend: Python FastAPI
- Database: PostgreSQL
- ORM: SQLAlchemy

## Docker Compose 启动

1. 复制并检查根目录 `.env`
2. 启动服务

```bash
docker compose up --build
```

启动后：

- 前端: `http://localhost`
- 后端健康检查: `http://localhost/api/v1/health`

默认管理员：

- 用户名: `admin`
- 密码: `.env` 中的 `ADMIN_DEFAULT_PASSWORD`
