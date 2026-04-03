# 车牌管理系统 - 系统架构文档

**版本**: 0.1.0
**日期**: 2026-04-02
**作者**: 小虾米（软件架构师）

---

## 1. 技术栈选型

| 层级 | 技术 | 选型理由 |
|------|------|----------|
| 前端框架 | Vue 3 + Composition API | 设计规范要求组件化开发，Vue 3 响应式系统适合看板实时刷新场景，Composition API 逻辑复用性更好 |
| 构建工具 | Vite | 开发启动快（< 300ms），HMR 热更新迅速，生产构建基于 Rollup 体积小 |
| UI 组件库 | Element Plus | 与设计规范的按钮、表格、弹窗、分页器等组件高度匹配，减少自定义组件工作量 |
| 图表库 | ECharts | PRD 要求折线图（高峰时段）和柱状图（收入统计），ECharts 交互性和定制性满足设计规范的 Tooltip、空状态需求 |
| HTTP 客户端 | Axios | 拦截器机制统一处理鉴权 Token 和错误提示，与 Element Plus Message 组件集成方便 |
| 路由 | Vue Router 4 | 支持路由守卫实现登录拦截，与设计规范的路由逻辑一致 |
| 状态管理 | Pinia | Vue 3 官方推荐，TypeScript 友好，适合管理全局配置（收费标准、车位总数）和登录状态 |
| 后端框架 | Node.js + Express | 轻量级，适合单停车场 MVP 场景；中间件生态成熟（JWT、CORS、文件上传）；前后端统一 JS 技术栈降低维护成本 |
| 数据库 | SQLite (better-sqlite3) | 单机部署无需数据库服务进程；满足 10 万条记录容量需求；零配置，Docker 镜像体积小；better-sqlite3 同步 API 简化代码 |
| 认证 | JWT (jsonwebtoken) | 无状态认证，不依赖服务端 Session 存储；适合 SPA 前后端分离架构 |
| 密码加密 | bcryptjs | PRD 明确要求 bcrypt 加密存储；bcryptjs 纯 JS 实现无原生依赖，Docker 部署无编译问题 |
| 参数校验 | express-validator | 声明式校验中间件，车牌号格式、必填字段等规则清晰可维护 |
| 文件导出 | json2csv | 进出记录导出 CSV 功能，流式写入支持大数据量 |
| 部署 | Docker + docker-compose | PRD 要求 Docker 单机部署；前后端 + SQLite 打包为一个镜像，开箱即用 |
| 进程管理 | PM2 (可选) | 生产环境进程守护、日志管理、自动重启 |

### 技术栈取舍说明

**为什么选 SQLite 而非 PostgreSQL/MySQL**：
- MVP 阶段为单停车场、单管理员场景，并发量极低
- SQLite 单文件数据库，备份即复制文件，运维成本为零
- 10 万条记录在 SQLite 上查询性能完全满足 500ms 响应要求（合理索引下毫秒级）
- 后续如需迁移到 PostgreSQL，SQL 方言差异小，迁移成本可控

**为什么选 Express 而非 FastAPI（Python）**：
- 团队 JS 技术栈统一，前后端共用语言减少上下文切换
- Express 中间件生态（cors、helmet、express-validator）成熟度高于 FastAPI 对应方案
- 单停车场场景无高并发需求，Node.js 性能足够

---

## 2. 系统架构图

### 2.1 整体架构

```mermaid
flowchart TD
    subgraph Browser["浏览器 (SPA)"]
        Vue["Vue 3 App"]
        Router["Vue Router"]
        Store["Pinia Store"]
        Charts["ECharts"]
    end

    subgraph Docker["Docker Container"]
        subgraph Frontend["前端静态资源"]
            Nginx["Nginx"]
            Static["Vite Build Output"]
        end
        subgraph Backend["后端服务 (Express)"]
            API["REST API"]
            Auth["JWT Auth Middleware"]
            Validator["express-validator"]
            Services["业务逻辑层"]
        end
        DB["SQLite Database"]
    end

    Vue -->|"HTTP Request"| Nginx
    Nginx -->|"API Proxy /api/*"| API
    Nginx -->|"Static Files"| Static
    API --> Auth
    Auth --> Validator
    Validator --> Services
    Services --> DB
    API -->|"JSON Response"| Vue
```

### 2.2 数据流

```mermaid
sequenceDiagram
    participant U as 管理员
    participant V as Vue App
    participant N as Nginx
    participant E as Express API
    participant D as SQLite

    U->>V: 操作页面
    V->>N: HTTP Request (带 JWT)
    N->>E: 转发 /api/* 请求
    E->>E: JWT 验证中间件
    E->>E: 参数校验
    E->>D: SQL 查询/写入
    D-->>E: 查询结果
    E-->>N: JSON Response
    N-->>V: HTTP Response
    V-->>U: 页面更新
```

---

## 3. 模块划分

### 3.1 前端模块

| 模块 | 路径 | 职责 |
|------|------|------|
| 登录模块 | `views/Login.vue` | 管理员登录、首次登录改密 |
| 统计看板 | `views/Dashboard.vue` | 实时车位概览、高峰时段折线图、收入统计柱状图 |
| 车牌管理 | `views/Plates.vue` | 车牌 CRUD、搜索、分页 |
| 进出记录 | `views/Records.vue` | 进出登记、筛选、导出 CSV |
| 系统设置 | `views/Settings.vue` | 车位总数、收费标准、修改密码 |
| 布局组件 | `components/Layout.vue` | 侧边导航 + 顶部栏 + 内容区 |
| API 封装 | `api/` | Axios 实例、各模块 API 调用函数 |
| 全局状态 | `stores/` | 用户信息、系统配置 |

### 3.2 后端模块

| 模块 | 路径 | 职责 | 对外接口 | 依赖模块 |
|------|------|------|----------|----------|
| 认证模块 | `routes/auth.js` | 登录、改密、Token 验证 | `POST /api/auth/login`, `PUT /api/auth/password` | 数据库 |
| 车牌管理模块 | `routes/plates.js` | 车牌 CRUD + 搜索 | `GET/POST/PUT/DELETE /api/plates` | 数据库、认证 |
| 进出记录模块 | `routes/records.js` | 进出登记、出场登记、查询筛选、导出 | `GET/POST/PUT /api/records`, `GET /api/records/export` | 数据库、认证、车牌模块 |
| 统计模块 | `routes/stats.js` | 车位概览、高峰分析、收入统计 | `GET /api/stats/*` | 数据库、认证 |
| 系统设置模块 | `routes/settings.js` | 配置读写 | `GET/PUT /api/settings` | 数据库、认证 |
| 中间件层 | `middleware/` | JWT 鉴权、参数校验、错误处理 | - | jsonwebtoken, express-validator |
| 数据访问层 | `db/` | 数据库初始化、SQL 封装 | - | better-sqlite3 |

### 3.3 数据流说明

1. **车牌管理流程**：前端提交表单 -> Express 校验车牌格式（正则）+ 唯一性 -> SQLite INSERT -> 返回结果
2. **进场流程**：前端输入车牌 -> 后端查询车牌表自动匹配类型 -> 插入进出记录（status=in） -> 更新在场计数
3. **出场流程**：前端选择在场记录 -> 提交出场时间 -> 后端计算停留时长 + 查询收费标准计算金额 -> UPDATE 记录
4. **统计看板**：后端聚合查询（在场车辆数按类型分组、按时段分组统计进场量、按月汇总收入） -> 返回 JSON -> 前端 ECharts 渲染
5. **导出 CSV**：后端按筛选条件查询 -> json2csv 转换 -> 以流式响应返回文件

---

## 4. 数据模型

### 4.1 ER 图

```mermaid
erDiagram
    ADMIN {
        integer id PK
        string username UK
        string password_hash
        boolean force_change_pwd
        datetime created_at
        datetime updated_at
    }

    PLATE {
        integer id PK
        string plate_number UK
        string owner_name
        string phone
        string vehicle_type
        date monthly_start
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

#### admin 表（管理员）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PRIMARY KEY, AUTOINCREMENT | 主键 |
| username | TEXT | NOT NULL, UNIQUE | 用户名，默认 admin |
| password_hash | TEXT | NOT NULL | bcrypt 加密后的密码 |
| force_change_pwd | INTEGER | NOT NULL, DEFAULT 1 | 是否需要强制修改密码（0/1） |
| created_at | TEXT | NOT NULL, DEFAULT CURRENT_TIMESTAMP | 创建时间 |
| updated_at | TEXT | NOT NULL | 更新时间 |

#### plate 表（车牌）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PRIMARY KEY, AUTOINCREMENT | 主键 |
| plate_number | TEXT | NOT NULL, UNIQUE | 车牌号 |
| owner_name | TEXT | NOT NULL | 业主姓名 |
| phone | TEXT | | 联系电话 |
| vehicle_type | TEXT | NOT NULL, CHECK IN ('monthly', 'temporary') | 车辆类型：月租/临时 |
| monthly_start | TEXT | | 月租有效期起始日期（ISO 格式），仅月租车辆 |
| monthly_end | TEXT | | 月租有效期截止日期（ISO 格式），仅月租车辆 |
| remark | TEXT | | 备注 |
| created_at | TEXT | NOT NULL, DEFAULT CURRENT_TIMESTAMP | 登记时间 |
| updated_at | TEXT | NOT NULL | 更新时间 |

#### record 表（进出记录）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PRIMARY KEY, AUTOINCREMENT | 记录 ID |
| plate_id | INTEGER | FOREIGN KEY REFERENCES plate(id) | 关联车牌 ID（允许 NULL，未登记车辆） |
| plate_number | TEXT | NOT NULL | 车牌号（冗余存储，防止删除车牌后丢失） |
| vehicle_type | TEXT | NOT NULL | 车辆类型：monthly / temporary / unregistered |
| entry_time | TEXT | NOT NULL | 进场时间（ISO 8601） |
| exit_time | TEXT | | 出场时间（ISO 8601），NULL 表示在场 |
| duration_minutes | INTEGER | | 停留时长（分钟），出场时计算 |
| fee | REAL | DEFAULT 0 | 应收金额（元），出场时根据收费标准计算 |
| status | TEXT | NOT NULL, CHECK IN ('in', 'out') | 状态：in=在场, out=已离场 |
| created_at | TEXT | NOT NULL, DEFAULT CURRENT_TIMESTAMP | 创建时间 |
| updated_at | TEXT | NOT NULL | 更新时间 |

#### setting 表（系统设置）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PRIMARY KEY, AUTOINCREMENT | 主键 |
| key | TEXT | NOT NULL, UNIQUE | 配置键名 |
| value | TEXT | NOT NULL | 配置值（JSON 字符串或简单值） |
| description | TEXT | | 配置说明 |
| updated_at | TEXT | NOT NULL | 更新时间 |

**setting 表初始数据**：

| key | value | description |
|-----|-------|-------------|
| total_spots | 100 | 车位总数 |
| monthly_rate | 200 | 月租收费标准（元/月） |
| temp_first_hour_rate | 5 | 临时首小时费率（元） |
| temp_addon_hour_rate | 3 | 临时后续每小时费率（元） |
| free_duration_minutes | 15 | 免费时长（分钟） |

### 4.3 索引策略

| 表 | 索引字段 | 索引类型 | 理由 |
|----|----------|----------|------|
| plate | plate_number | UNIQUE | 唯一性约束 + 搜索高频字段 |
| plate | owner_name | INDEX | 模糊搜索高频字段 |
| plate | vehicle_type | INDEX | 按类型筛选 |
| record | plate_number | INDEX | 进出场按车牌查询 |
| record | entry_time | INDEX | 按时间范围筛选 + 倒序排列 |
| record | status | INDEX | 按在场/离场状态筛选 |
| record | vehicle_type | INDEX | 按车辆类型筛选 |
| setting | key | UNIQUE | 配置键唯一 |

### 4.4 数据分层

- **热数据**：在场状态的进出记录（status='in'），统计看板每 30 秒轮询；系统设置，每次计费时读取
- **温数据**：近 30 天的进出记录，日常查询和导出
- **冷数据**：30 天以上的进出记录，查询频率低但需保留以支持"近 6 个月收入趋势"

> MVP 阶段数据量小（10 万条以内），不做冷热数据物理分离，通过索引保证查询性能即可。

---

## 5. 目录结构说明

### 5.1 项目整体目录

```
002vehicle-plate-management/
├── docs/                          # 项目文档
│   ├── product-manager/           # PRD
│   ├── ux-ui-designer/            # 设计规范
│   └── software-architect/        # 架构文档（本文件）
├── client/                        # 前端项目（Vue 3）
│   ├── public/
│   ├── src/
│   │   ├── api/                   # API 请求封装
│   │   │   ├── index.js           # Axios 实例 + 拦截器
│   │   │   ├── auth.js            # 认证相关 API
│   │   │   ├── plates.js          # 车牌管理 API
│   │   │   ├── records.js         # 进出记录 API
│   │   │   ├── stats.js           # 统计 API
│   │   │   └── settings.js        # 系统设置 API
│   │   ├── assets/                # 静态资源
│   │   ├── components/            # 公共组件
│   │   │   ├── Layout.vue         # 主布局（侧边栏+顶部栏）
│   │   │   ├── Sidebar.vue        # 侧边导航
│   │   │   ├── Header.vue         # 顶部栏
│   │   │   └── ...
│   │   ├── router/                # 路由配置
│   │   │   └── index.js
│   │   ├── stores/                # Pinia 状态管理
│   │   │   ├── auth.js            # 登录状态
│   │   │   └── settings.js        # 全局配置
│   │   ├── views/                 # 页面视图
│   │   │   ├── Login.vue
│   │   │   ├── Dashboard.vue
│   │   │   ├── Plates.vue
│   │   │   ├── Records.vue
│   │   │   └── Settings.vue
│   │   ├── utils/                 # 工具函数
│   │   │   ├── plate-validator.js # 车牌号校验
│   │   │   └── format.js          # 格式化函数
│   │   ├── App.vue
│   │   └── main.js
│   ├── index.html
│   ├── vite.config.js
│   └── package.json
├── server/                        # 后端项目（Express）
│   ├── src/
│   │   ├── index.js               # 入口文件
│   │   ├── app.js                 # Express 应用配置
│   │   ├── middleware/
│   │   │   ├── auth.js            # JWT 鉴权中间件
│   │   │   └── error-handler.js   # 全局错误处理
│   │   ├── routes/
│   │   │   ├── auth.js            # 认证路由
│   │   │   ├── plates.js          # 车牌管理路由
│   │   │   ├── records.js         # 进出记录路由
│   │   │   ├── stats.js           # 统计路由
│   │   │   └── settings.js        # 系统设置路由
│   │   ├── services/              # 业务逻辑层
│   │   │   ├── auth.js
│   │   │   ├── plates.js
│   │   │   ├── records.js
│   │   │   ├── stats.js
│   │   │   └── fee-calculator.js  # 费用计算
│   │   └── db/
│   │       ├── index.js           # 数据库连接 + 初始化
│   │       └── seed.js            # 初始数据（默认管理员、默认设置）
│   ├── data/                      # SQLite 数据文件目录
│   │   └── .gitkeep
│   ├── package.json
│   └── .env.example               # 环境变量示例
├── docker-compose.yml             # Docker 编排
├── Dockerfile                     # 前后端一体化镜像
└── .gitignore
```

### 5.2 关键设计决策

1. **前后端分离但同仓库**：client/ 和 server/ 在同一 Git 仓库，方便 Docker 打包为单镜像
2. **Nginx 作为统一入口**：生产环境 Nginx 托管前端静态资源并反向代理 API 请求到 Express，开发环境 Vite dev server 直接代理
3. **SQLite 数据文件外挂**：`server/data/` 目录通过 Docker Volume 挂载，保证容器重建不丢失数据

---

## 6. 部署拓扑

### 6.1 部署模式

单体部署：前端静态资源 + Nginx + Express + SQLite 打包为一个 Docker 镜像。

### 6.2 Docker 架构

```mermaid
flowchart TD
    subgraph Host["宿主机"]
        subgraph Container["Docker Container"]
            Nginx["Nginx :80"]
            Express["Express :3000"]
            SQLiteFile["SQLite File"]
        end
        Volume["Docker Volume: /app/server/data"]
    end

    User["管理员浏览器"] -->|"HTTP :80"| Nginx
    Nginx -->|"静态文件"| Frontend["前端资源"]
    Nginx -->|"/api/* 代理"| Express
    Express --> SQLiteFile
    SQLiteFile -.->|"持久化"| Volume
```

### 6.3 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| PORT | 3000 | Express 监听端口 |
| JWT_SECRET | (必填) | JWT 签名密钥 |
| JWT_EXPIRES_IN | 24h | Token 有效期 |
| DB_PATH | ./data/database.db | SQLite 数据库文件路径 |
| ADMIN_DEFAULT_PASSWORD | admin123 | 默认管理员初始密码 |

### 6.4 环境划分

| 环境 | 用途 | 说明 |
|------|------|------|
| 开发环境 | 本地开发 | Vite dev server (5173) + Express (3000)，Vite 配置 proxy |
| 生产环境 | Docker 部署 | Nginx (80) + Express (3000)，单容器 |

---

## 7. 非功能需求落地方案

### 7.1 性能目标

| 指标 | 目标 | 方案 |
|------|------|------|
| 首屏加载 | < 2s | Vite 生产构建 + Gzip + 静态资源 CDN 缓存 |
| API 响应 | < 500ms | SQLite 合理索引 + 查询优化（避免全表扫描） |
| 看板刷新 | 30s 内 | 前端 setInterval 轮询，统计查询使用内存缓存 |
| 数据容量 | 10 万条记录 | SQLite 单表百万级无压力，索引覆盖查询条件 |

### 7.2 高可用策略

- Docker restart policy: `unless-stopped`，容器异常退出自动重启
- SQLite WAL 模式：提高并发读写性能，减少写锁阻塞
- 数据备份：每日定时脚本 `cp database.db backup/database_YYYYMMDD.db`，保留最近 30 天备份

### 7.3 安全基线

| 措施 | 说明 |
|------|------|
| HTTPS | 生产环境 Nginx 配置 SSL 证书（MVP 阶段可选，内网部署可暂不用） |
| 密码存储 | bcrypt，salt rounds = 10 |
| 接口鉴权 | JWT Bearer Token，除登录接口外所有 API 均需鉴权 |
| XSS 防护 | 前端 Vue 模板自动转义 + 后端输入清洗 |
| SQL 注入 | 使用参数化查询（better-sqlite3 的 prepared statements） |
| CORS | 生产环境仅允许同域请求（Nginx 统一入口） |
| 安全头 | Helmet 中间件设置 X-Content-Type-Options、X-Frame-Options 等 |

---

## 8. 待确认项

- [待确认 1] 设计规范中"记住我"功能是否纳入 MVP（建议不做，影响 JWT 过期策略设计）
- [待确认 2] 统计看板时间范围是否需要自定义范围（建议 MVP 仅支持预设：近 7 天 / 近 30 天）
- [待确认 3] 进出记录导出文件命名格式（建议：`进出记录_YYYYMMDD_YYYYMMDD.csv`）
- [待确认 4] 未登记车辆出场时是否按临时费率计费（建议是）
- [待确认 5] 月租车辆是否在进出记录中免除费用计算（建议是，fee = 0）
