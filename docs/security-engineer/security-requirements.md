# 车牌管理系统 - 安全需求清单

**版本**: 0.1.0
**日期**: 2026-04-02
**作者**: 小虾米（安全工程师）

---

## 1. 系统安全边界

### 1.1 外部入口

| 入口 | 类型 | 风险说明 |
|------|------|----------|
| `POST /api/v1/auth/login` | 无鉴权接口 | 暴露在公网，是暴力破解的唯一切入点 |
| `GET /api/v1/*`（所有业务接口） | JWT 鉴权 | Token 泄露或绕过则全线失守 |
| Nginx :80 | HTTP 入口 | 未强制 HTTPS 时存在中间人攻击风险 |
| Docker Volume | 持久化存储 | SQLite 文件直接可读，物理访问即全量数据 |

### 1.2 敏感数据资产

| 数据 | 存储位置 | 敏感级别 | 说明 |
|------|----------|----------|------|
| 管理员密码哈希 | admin.password_hash | 高 | bcrypt 哈希，泄露后可离线爆破 |
| JWT Secret | 环境变量 JWT_SECRET | 极高 | 泄露等于伪造任意 Token |
| 业主姓名 | plate.owner_name | 中 | 个人身份信息（PII） |
| 联系电话 | plate.phone | 中 | PII，可被用于骚扰或社工 |
| 车牌号 | plate.plate_number / record.plate_number | 中 | 关联业主身份，属于车辆轨迹信息 |
| 收费金额 | record.fee | 低 | 业务数据，但篡改可造成经济损失 |
| 系统配置 | setting.* | 低 | 收费标准被篡改直接影响计费 |

### 1.3 信任边界划分

```
[互联网] --HTTP--> [Nginx:80] --proxy--> [Express:3000] --SQL--> [SQLite]
                     |                      |                     |
                   边界1                   边界2                边界3
                (HTTPS终止)          (JWT鉴权)           (文件权限)
```

- **边界 1**：互联网到 Nginx，MVP 阶段可能无 HTTPS，数据明文传输
- **边界 2**：Nginx 到 Express，容器内部通信，可信
- **边界 3**：Express 到 SQLite 文件，需文件系统权限控制

---

## 2. STRIDE 威胁分析

### S — Spoofing（身份伪造）

| 编号 | 攻击场景 | 影响范围 | 风险等级 | 对应接口/模块 |
|------|----------|----------|----------|---------------|
| S-01 | 暴力破解管理员密码，穷举 username/password 组合 | 系统完全失控 | 高 | `POST /auth/login` |
| S-02 | JWT Secret 泄露或过短，攻击者伪造有效 Token | 系统完全失控 | 高 | JWT 中间件 |
| S-03 | 窃取他人 JWT Token（XSS 或网络嗅探），冒充管理员 | 数据泄露/篡改 | 高 | 所有业务接口 |
| S-04 | 默认密码 `admin123` 未修改，直接登录 | 系统完全失控 | 高 | seed.js 初始数据 |

### T — Tampering（数据篡改）

| 编号 | 攻击场景 | 影响范围 | 风险等级 | 对应接口/模块 |
|------|----------|----------|----------|---------------|
| T-01 | SQL 注入：车牌号搜索、记录筛选中拼接 SQL | 数据泄露/删除/提权 | 高 | 车牌搜索、记录查询、导出 |
| T-02 | 篡改收费配置（totalSpots、费率），造成计费异常 | 经济损失 | 中 | `PUT /settings` |
| T-03 | 伪造出场时间（exitTime 早于 entryTime），导致计费异常 | 计费逻辑绕过 | 中 | `PUT /records/:id/exit` |
| T-04 | 中间人篡改 API 响应（无 HTTPS 时） | 前端展示伪造数据 | 中 | 所有接口（MVP 无 HTTPS） |

### R — Repudiation（抵赖）

| 编号 | 攻击场景 | 影响范围 | 风险等级 | 对应接口/模块 |
|------|----------|----------|----------|---------------|
| R-01 | 管理员否认修改过收费配置 | 无法追溯责任 | 低 | `PUT /settings` |
| R-02 | 管理员否认删除过车牌记录 | 数据丢失无法追责 | 低 | `DELETE /plates/:id` |
| R-03 | 管理员否认登记过进出记录 | 业务纠纷 | 低 | `POST /records`, `PUT /records/:id/exit` |

### I — Information Disclosure（信息泄露）

| 编号 | 攻击场景 | 影响范围 | 风险等级 | 对应接口/模块 |
|------|----------|----------|----------|---------------|
| I-01 | SQLite 数据文件被直接下载（路径猜测） | 全量数据泄露 | 高 | Docker Volume / data/ |
| I-02 | 错误响应泄露栈信息或 SQL 语句 | 辅助后续攻击 | 中 | 全局错误处理 |
| I-03 | 无 HTTPS，网络嗅探获取 JWT Token | Token 泄露 | 中 | 所有接口 |
| I-04 | 导出 CSV 接口被滥用，批量下载业主信息 | PII 批量泄露 | 中 | `GET /records/export` |
| I-05 | JWT Payload 未加密，直接解码可读用户信息 | 信息泄露 | 低 | JWT 中间件 |
| I-06 | Nginx 或 Express 版本号暴露 | 辅助漏洞利用 | 低 | HTTP 响应头 |

### D — Denial of Service（拒绝服务）

| 编号 | 攻击场景 | 影响范围 | 风险等级 | 对应接口/模块 |
|------|----------|----------|----------|---------------|
| D-01 | 登录接口暴力请求，消耗服务器资源 | 服务不可用 | 中 | `POST /auth/login` |
| D-02 | 导出接口请求超大时间范围（逼近 365 天上限） | 内存耗尽/CPU 打满 | 中 | `GET /records/export` |
| D-03 | 车牌搜索接口高频调用（自动补全场景） | 数据库 IO 打满 | 低 | `GET /plates/search` |
| D-04 | 统计看板 30 秒轮询被多标签页放大 | 数据库连接耗尽 | 低 | `GET /stats/*` |

### E — Elevation of Privilege（权限提升）

| 编号 | 攻击场景 | 影响范围 | 风险等级 | 对应接口/模块 |
|------|----------|----------|----------|---------------|
| E-01 | 系统仅单管理员角色，无法权限分级；一旦 Token 泄露即最高权限 | 全系统 | 中 | 整体架构 |
| E-02 | JWT 无 audience/issuer 校验，跨系统 Token 复用 | 鉴权绕过 | 低 | JWT 中间件 |
| E-03 | SQLite 文件可写，直接修改 admin 表写入已知哈希 | 完全提权 | 中 | Docker Volume |

---

## 3. 高风险接口清单

以下接口需在开发和测试阶段重点防护：

| 优先级 | 接口 | 风险点 | 防护重点 |
|--------|------|--------|----------|
| P0 | `POST /auth/login` | 暴力破解 | 登录频率限制 + 失败锁定 |
| P0 | 所有 JWT 鉴权接口 | Token 伪造/窃取 | HTTPS + HttpOnly/Cookie 或安全存储 |
| P0 | `GET /plates/search` | LIKE 注入 | 参数化查询 |
| P1 | `GET /records/export` | 批量数据导出 | 导出频率限制 + 时间范围限制 |
| P1 | `PUT /settings` | 配置篡改 | 操作日志记录 |
| P1 | `PUT /records/:id/exit` | 计费逻辑绕过 | exitTime >= entryTime 服务端校验 |
| P2 | `GET /stats/*` | 轮询放大 | 响应缓存 |

---

## 4. 数据敏感点识别

| 数据字段 | 当前存储方式 | 建议处理 | 优先级 |
|----------|-------------|----------|--------|
| password_hash | bcrypt 哈希 | 已安全，salt rounds >= 10 即可 | -- |
| JWT_SECRET | 环境变量 | 必须使用强随机字符串（>= 32 字节） | P0 |
| phone | 明文存储 | MVP 阶段可接受；后续考虑加密存储 | P2 |
| owner_name | 明文存储 | MVP 阶段可接受；导出时注意访问控制 | P2 |
| plate_number | 明文存储、冗余存储于 record 表 | 业务必需；导出接口需鉴权 | P1 |
| JWT Token（前端） | localStorage | 改为内存存储或 httpOnly Cookie | P1 |

---

## 5. 安全加固要求

### P0 — 必须实现（不实现则不建议上线）

#### 5.1 认证与鉴权

- [ ] **JWT Secret 强度**：JWT_SECRET 必须使用加密安全随机字符串，长度 >= 32 字节，禁止使用 `admin123`、`secret` 等弱密钥
- [ ] **JWT Token 结构**：Payload 仅包含 `id` 和 `username`，禁止包含密码哈希等敏感字段；设置 `expiresIn` 不超过 24 小时
- [ ] **JWT 校验完整性**：中间件必须验证 Token 的签名、过期时间；无效 Token 返回 401，不泄露具体失败原因
- [ ] **默认密码强制修改**：首次登录后 `forceChangePassword = true` 时，必须拦截所有业务请求，仅放行 `PUT /auth/password`，直到密码修改完成
- [ ] **密码强度要求**：新密码最少 6 位（API 规范已定义），建议额外要求包含字母和数字
- [ ] **密码存储**：bcryptjs hash，salt rounds >= 10

```javascript
// JWT 中间件参考实现
const jwt = require('jsonwebtoken');

function authMiddleware(req, res, next) {
  const authHeader = req.headers.authorization;
  if (!authHeader || !authHeader.startsWith('Bearer ')) {
    return res.status(401).json({ code: 401, message: '未认证', data: null });
  }

  const token = authHeader.split(' ')[1];
  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    req.user = decoded;
    next();
  } catch (err) {
    // 统一返回 401，不区分过期/签名无效/格式错误
    return res.status(401).json({ code: 401, message: '认证已过期，请重新登录', data: null });
  }
}
```

#### 5.2 输入校验

- [ ] **SQL 注入防护**：所有数据库查询必须使用 better-sqlite3 的 `prepared statements`（参数化查询），禁止字符串拼接 SQL

```javascript
// 正确：参数化查询
const stmt = db.prepare('SELECT * FROM plate WHERE plate_number LIKE ?');
const rows = stmt.all(`%${keyword}%`);

// 错误：字符串拼接
// const rows = db.prepare(`SELECT * FROM plate WHERE plate_number LIKE '%${keyword}%'`).all();
```

- [ ] **车牌号格式校验**：服务端必须使用正则校验车牌号格式，不接受任意字符串
- [ ] **分页参数校验**：page >= 1，pageSize 限制为 10/20/50，防止恶意大 pageSize 导致内存溢出
- [ ] **时间参数校验**：startDate、endDate 必须校验为合法日期格式（YYYY-MM-DD），日期范围不超过 365 天
- [ ] **排序参数白名单**：sortBy 仅允许 `entry_time`、`exit_time`、`fee` 等已知字段，sortOrder 仅允许 `asc`/`desc`
- [ ] **请求体大小限制**：Express 配置 `express.json({ limit: '1mb' })`，防止超大请求体

#### 5.3 接口安全

- [ ] **登录频率限制**：同一 IP 每分钟最多 10 次登录请求；同一用户名连续失败 5 次后锁定 15 分钟

```javascript
// 登录限流参考实现（内存存储，MVP 足够）
const loginAttempts = new Map(); // key: username, value: { count, lockUntil }

function checkLoginLimit(username) {
  const record = loginAttempts.get(username);
  if (record && record.lockUntil && Date.now() < record.lockUntil) {
    const remainMinutes = Math.ceil((record.lockUntil - Date.now()) / 60000);
    throw new Error(`账户已锁定，请 ${remainMinutes} 分钟后重试`);
  }
}

function recordLoginFailure(username) {
  const record = loginAttempts.get(username) || { count: 0 };
  record.count += 1;
  if (record.count >= 5) {
    record.lockUntil = Date.now() + 15 * 60 * 1000; // 锁定 15 分钟
    record.count = 0;
  }
  loginAttempts.set(username, record);
}

function recordLoginSuccess(username) {
  loginAttempts.delete(username);
}
```

- [ ] **全局速率限制**：所有 API 接口每 IP 每分钟最多 120 次请求（express-rate-limit）
- [ ] **安全响应头**：使用 helmet 中间件，至少包含以下配置：

```javascript
const helmet = require('helmet');
app.use(helmet({
  contentSecurityPolicy: false, // MVP 阶段可关闭 CSP
  hsts: false,                  // MVP 无 HTTPS 暂不开 HSTS
}));
// 确保至少设置：
// X-Content-Type-Options: nosniff
// X-Frame-Options: DENY
// X-XSS-Protection: 0 (现代浏览器不需要)
```

- [ ] **CORS 配置**：生产环境 Nginx 统一入口不做 CORS；开发环境仅允许 `http://localhost:5173`

#### 5.4 错误处理

- [ ] **全局错误处理**：捕获所有未处理异常，返回统一错误响应，不泄露栈信息、SQL 语句、文件路径等内部信息

```javascript
// 全局错误处理中间件
app.use((err, req, res, next) => {
  console.error('[Error]', err); // 服务端日志记录完整信息
  res.status(500).json({
    code: 500,
    message: '服务器内部错误',
    data: null,
  });
});
```

- [ ] **404 处理**：未匹配的路由返回统一 404 响应，不暴露路由列表
- [ ] **隐藏版本信息**：Express 禁用 `x-powered-by` 头（helmet 默认处理）；Nginx 配置 `server_tokens off`

### P1 — 建议实现（显著提升安全性）

#### 5.5 Token 安全增强

- [ ] **前端 Token 存储**：优先使用内存变量（Pinia store）存储 Token，配合 sessionStorage 跨标签页共享；避免使用 localStorage（XSS 可读取）
- [ ] **Token 刷新机制**：Token 有效期 24 小时，到期后前端自动跳转登录页；MVP 阶段不做 refresh token
- [ ] **单点登录**：记录 Token 签发时间，修改密码后旧 Token 在服务端校验时失效（对比 password 更新时间与 Token iat）

#### 5.6 数据安全

- [ ] **SQLite 文件保护**：data/ 目录不对外暴露；Nginx 不代理 data/ 路径；Docker 内文件权限设为 600
- [ ] **导出接口防护**：导出操作记录审计日志；单次导出上限 365 天（已有）；建议增加导出频率限制（每分钟 1 次）
- [ ] **敏感数据脱敏**：API 响应中 phone 字段可选脱敏（如 `138****8000`），MVP 阶段可不做但需预留接口

#### 5.7 审计日志

- [ ] **关键操作记录**：登录（成功/失败）、修改密码、修改系统设置、删除车牌，记录操作时间、IP 地址
- [ ] **日志存储**：写入文件 `server/data/audit.log`，日志格式为 JSON Lines

```javascript
// 审计日志参考格式
const auditLog = {
  timestamp: '2026-04-02T14:30:00.000Z',
  action: 'LOGIN_SUCCESS',
  user: 'admin',
  ip: '192.168.1.100',
  detail: { method: 'POST', path: '/api/v1/auth/login' },
};
```

### P2 — 后续跟进（MVP 之后迭代）

- [ ] **HTTPS 强制**：生产环境配置 SSL 证书，Nginx 开启 HTTPS 并 301 重定向 HTTP
- [ ] **CSP 策略**：配置 Content-Security-Policy，限制脚本来源
- [ ] **数据库加密**：SQLite 启用 SQLCipher 扩展，加密静态数据
- [ ] **双因素认证**：管理员登录增加验证码或 TOTP
- [ ] **phone/owner_name 加密存储**：使用 AES-256 加密敏感 PII 字段
- [ ] **登录日志可查看**：管理后台可查看最近登录记录

---

## 6. 安全编码检查清单

以下清单供后端工程师和前端工程师在开发过程中逐项自查。

### 后端工程师检查清单

| # | 检查项 | 验证方式 | 状态 |
|---|--------|----------|------|
| 1 | 所有数据库查询使用 prepared statements（参数化查询），无字符串拼接 SQL | 代码 review + grep 检查拼接模式 | [ ] |
| 2 | JWT 中间件应用于除 `POST /auth/login` 外的所有路由 | 检查路由注册顺序 | [ ] |
| 3 | JWT_SECRET 从环境变量读取，不硬编码 | 检查代码无硬编码密钥 | [ ] |
| 4 | bcryptjs salt rounds >= 10 | 检查 hash 调用参数 | [ ] |
| 5 | 所有用户输入经过 express-validator 校验后才进入业务逻辑 | 检查每个路由的校验链 | [ ] |
| 6 | 分页参数 page/pageSize 有上下界限制 | 传入负数、超大数测试 | [ ] |
| 7 | 排序字段 sortBy 使用白名单校验 | 传入非法字段名测试 | [ ] |
| 8 | 模糊搜索使用参数化 LIKE，非字符串拼接 | 传入 `%` 和 `'` 测试 | [ ] |
| 9 | 错误响应不包含栈信息、SQL 语句、文件路径 | 触发 500 错误检查响应体 | [ ] |
| 10 | helmet 中间件已启用 | 检查响应头 X-Content-Type-Options 等 | [ ] |
| 11 | express.json 设置 limit 防止超大请求体 | 检查 app 配置 | [ ] |
| 12 | 登录接口有频率限制和失败锁定 | 连续错误登录测试 | [ ] |
| 13 | 全局有 IP 级别的请求频率限制 | 检查 express-rate-limit 配置 | [ ] |
| 14 | 首次登录强制改密逻辑生效 | forceChangePassword=true 时请求业务接口返回正确拦截 | [ ] |
| 15 | exitTime 服务端校验 >= entryTime | 传入早于 entryTime 的 exitTime 测试 | [ ] |
| 16 | CORS 仅允许开发环境 localhost | 检查 CORS 中间件配置 | [ ] |
| 17 | SQLite 数据文件路径不通过 URL 可访问 | 尝试访问 /data/database.db | [ ] |
| 18 | 关键操作（登录、改密、改配置、删除）有审计日志 | 检查日志输出 | [ ] |
| 19 | Nginx 不暴露版本号 | 检查响应头 Server 字段 | [ ] |
| 20 | 导出接口时间范围校验不超过 365 天 | 传入跨度过大日期测试 | [ ] |

### 前端工程师检查清单

| # | 检查项 | 验证方式 | 状态 |
|---|--------|----------|------|
| 1 | JWT Token 存储在内存/Pinia + sessionStorage，不存 localStorage | 检查 Token 存储代码 | [ ] |
| 2 | Axios 拦截器统一处理 401 响应，自动跳转登录页 | Token 过期后观察行为 | [ ] |
| 3 | 所有页面组件在路由守卫中检查登录状态 | 未登录时直接访问业务 URL 测试 | [ ] |
| 4 | 密码不在 URL 参数中传输，仅在 POST 请求体中 | 检查登录请求格式 | [ ] |
| 5 | 用户输入展示时 Vue 模板自动转义（不使用 v-html） | 检查是否使用 v-html | [ ] |
| 6 | 车牌号在前端也做格式校验（减少无效请求） | 输入非法车牌号测试 | [ ] |
| 7 | 表单提交时清理前后空格（trim） | 输入含空格的车牌号测试 | [ ] |
| 8 | 敏感操作（删除车牌、修改配置）有二次确认弹窗 | 观察删除流程 | [ ] |
| 9 | 登录页面无"记住我"功能（MVP 阶段不实现） | 检查登录页 | [ ] |
| 10 | Axios 不在控制台打印 Token 等敏感信息 | 检查拦截器日志代码 | [ ] |

---

## 7. 环境变量安全要求

| 变量 | 要求 | 错误示例 |
|------|------|----------|
| `JWT_SECRET` | >= 32 字节随机字符串，使用 `openssl rand -hex 32` 生成 | `secret`, `123456`, `jwt-secret` |
| `JWT_EXPIRES_IN` | <= 24h | `365d`, `never` |
| `ADMIN_DEFAULT_PASSWORD` | 首次部署后立即通过系统修改密码 | 长期使用默认值 |
| `DB_PATH` | 路径在 data/ 目录下，文件权限 600 | 指向 /tmp 等公开目录 |

`.env` 文件必须加入 `.gitignore`，禁止提交到版本控制。

---

## 8. Docker 部署安全要求

- [ ] Dockerfile 使用非 root 用户运行 Express（`USER node`）
- [ ] SQLite 数据文件通过 Volume 挂载，文件权限 600
- [ ] 容器内仅暴露必要端口（80）
- [ ] 不在镜像中包含 `.env` 文件，通过环境变量注入
- [ ] docker-compose.yml 中 JWT_SECRET 设为必填项，不提供默认值

---

## 9. 待确认项

- [确认 1]：生产环境是否强制 HTTPS？若内网部署且网络可信，MVP 阶段可暂不实施，但需在部署文档中注明安全风险
- [确认 2]：审计日志是否纳入 MVP 范围？建议至少记录登录成功/失败和系统设置变更
- [确认 3]：是否需要导出操作的二次确认或验证码机制？防止 Token 泄露后批量拖库
- [确认 4]：SQLite 数据文件是否需要定期自动备份？架构文档提到每日备份脚本，是否纳入 MVP
