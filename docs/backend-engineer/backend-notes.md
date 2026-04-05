## 1. 环境要求

- Node.js >= 18.0.0
- 数据库：SQLite（better-sqlite3，随依赖安装）
- 其他依赖：见 package.json

## 2. 本地启动

```bash
# 进入后端目录
cd src/backend

# 安装依赖
npm install

# 配置环境变量
cp .env.example .env
# 编辑 .env，将 JWT_SECRET 替换为随机字符串（建议执行：openssl rand -hex 32）

# 启动服务
npm run dev
# 或
npm start
```

服务启动后访问 `http://localhost:3000/api/v1`。

首次启动时数据库自动初始化：
- 创建 SQLite 数据文件 `src/backend/db/database.sqlite`
- 建表并创建索引
- 写入默认管理员账号和默认系统设置

## 3. 目录说明

| 目录/文件 | 说明 |
|-----------|------|
| `index.js` | Express 应用入口，注册中间件和路由 |
| `db/init.js` | 数据库初始化（建表、索引、种子数据） |
| `db/database.sqlite` | SQLite 数据文件（自动生成，勿手动编辑） |
| `middleware/auth.js` | JWT 鉴权中间件 + 强制改密中间件 |
| `middleware/errorHandler.js` | 全局错误处理 + 404 处理 |
| `middleware/loginLimiter.js` | 登录失败限流（5 次失败锁定 15 分钟） |
| `routes/auth.js` | 认证路由：登录、获取用户信息、修改密码 |
| `routes/plates.js` | 车牌管理路由：CRUD + 搜索自动补全 |
| `routes/records.js` | 进出记录路由：登记进出场、列表筛选、导出 CSV |
| `routes/stats.js` | 统计看板路由：车位概览、高峰时段、收入统计 |
| `routes/settings.js` | 系统设置路由：获取/更新配置 |
| `utils/fee.js` | 停车费用计算工具 |

## 4. 环境变量说明

| 变量名 | 说明 | 示例 |
|--------|------|------|
| PORT | 服务端口 | 3000 |
| JWT_SECRET | JWT 签名密钥（>= 32 字节随机字符串） | `openssl rand -hex 32` 生成 |
| JWT_EXPIRES_IN | Token 有效期 | 24h |
| DB_PATH | SQLite 数据库文件路径 | ./db/database.sqlite |
| ADMIN_DEFAULT_PASSWORD | 默认管理员初始密码 | admin123 |
| CORS_ORIGIN | 允许的前端跨域地址 | http://localhost:5173 |

## 5. 默认账号

- 用户名：`admin`
- 密码：`admin123`
- 首次登录后强制修改密码（`forceChangePassword = true`）

## 6. 已实现接口清单

| 接口 | 方法 | 说明 | 状态 |
|------|------|------|------|
| /api/v1/auth/login | POST | 管理员登录 | 已完成 |
| /api/v1/auth/me | GET | 获取当前用户信息 | 已完成 |
| /api/v1/auth/password | PUT | 修改密码 | 已完成 |
| /api/v1/plates | GET | 获取车牌列表（分页+搜索） | 已完成 |
| /api/v1/plates/:id | GET | 获取车牌详情 | 已完成 |
| /api/v1/plates | POST | 新增车牌 | 已完成 |
| /api/v1/plates/:id | PUT | 编辑车牌 | 已完成 |
| /api/v1/plates/:id | DELETE | 删除车牌 | 已完成 |
| /api/v1/plates/search | GET | 搜索车牌（自动补全） | 已完成 |
| /api/v1/records | GET | 获取进出记录列表（筛选+分页） | 已完成 |
| /api/v1/records | POST | 登记进场 | 已完成 |
| /api/v1/records/:id/exit | PUT | 登记出场（自动计费） | 已完成 |
| /api/v1/records/export | GET | 导出进出记录 CSV | 已完成 |
| /api/v1/records/check-in | GET | 检查车牌在场状态 | 已完成 |
| /api/v1/stats/parking-overview | GET | 实时车位概览 | 已完成 |
| /api/v1/stats/peak-hours | GET | 高峰时段分析 | 已完成 |
| /api/v1/stats/revenue | GET | 收入统计 | 已完成 |
| /api/v1/settings | GET | 获取系统设置 | 已完成 |
| /api/v1/settings | PUT | 更新系统设置 | 已完成 |

## 7. 安全措施落地情况

| 措施 | 状态 | 说明 |
|------|------|------|
| 参数化查询（防 SQL 注入） | 已落实 | 所有 better-sqlite3 查询使用 prepared statements |
| JWT Secret 从环境变量读取 | 已落实 | 不硬编码，.env.example 仅作示例 |
| 登录限流 | 已落实 | 同一用户连续失败 5 次锁定 15 分钟 |
| 全局速率限制 | 已落实 | 每 IP 每分钟 120 次（express-rate-limit） |
| 首次登录强制改密 | 已落实 | forceChangePassword=true 时拦截业务接口 |
| 全局错误处理不泄露栈信息 | 已落实 | 500 仅返回"服务器内部错误" |
| helmet 安全头 | 已落实 | X-Content-Type-Options / X-Frame-Options 等 |
| CORS 配置 | 已落实 | 默认仅允许 localhost:5173 |
| 请求体大小限制 | 已落实 | express.json limit: 1mb |
| 车牌号格式校验 | 已落实 | 正则匹配蓝牌(7位)和绿牌(8位) |
| 分页参数校验 | 已落实 | page >= 1, pageSize 限 10/20/50 |
| 排序字段白名单 | 已落实 | sortBy 仅允许 entry_time/exit_time/fee 等 |
| 出场时间校验 | 已落实 | exitTime >= entryTime |
| 导出日期范围限制 | 已落实 | 不超过 365 天 |
| 密码加密存储 | 已落实 | bcryptjs, salt rounds = 10 |

## 8. 费用计算规则

1. 月租车辆：fee = 0
2. 停留时长 <= 免费时长（默认 15 分钟）：fee = 0
3. 临时/未登记车辆：
   - 首小时：temp_first_hour_rate（默认 5 元）
   - 后续每小时：temp_addon_hour_rate（默认 3 元），不足 1 小时按 1 小时计

## 9. 变更记录

- [2026-04-02] [新增] 完成全部 19 个 API 接口实现，包含认证、车牌管理、进出记录、统计看板、系统设置五大模块
- [2026-04-05] [修复] B001 - SQLite datetime 时区丢失导致出场/统计接口崩溃：新增 `ensure_aware()` 辅助函数，在 records_service 和 stats_service 的 datetime 运算前补上 UTC 时区
- [2026-04-05] [修复] B002 - 登录接口不返回 forceChangePassword 字段：在 auth_service.login 返回值中增加 forceChangePassword
- [2026-04-05] [修复] B003 - 未实现 forceChangePassword 拦截中间件：新增 `require_password_changed` 依赖函数，在 plates/records/settings/stats 路由及 auth/me 中应用，force_change_pwd=True 时只允许访问 PUT /auth/password
