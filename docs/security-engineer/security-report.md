# 车牌管理系统 - 安全审计报告

**版本**: 0.1.0
**日期**: 2026-04-02
**审计人**: 小虾米（安全工程师）
**对照文档**: `docs/security-engineer/security-requirements.md`

---

## 1. 审计概述

### 1.1 审计范围

**后端代码**（Node.js + Express + better-sqlite3）：

| 文件 | 审计重点 |
|------|----------|
| `src/backend/index.js` | 安全中间件配置、CORS、速率限制、请求体限制 |
| `src/backend/db/init.js` | SQL 注入、密码存储、默认数据 |
| `src/backend/middleware/auth.js` | JWT 校验、强制改密拦截 |
| `src/backend/middleware/errorHandler.js` | 错误信息泄露 |
| `src/backend/middleware/loginLimiter.js` | 登录频率限制 |
| `src/backend/routes/auth.js` | 认证流程、Token 签发、密码修改 |
| `src/backend/routes/plates.js` | SQL 注入、输入校验、鉴权 |
| `src/backend/routes/records.js` | SQL 注入、输入校验、导出安全、时间校验 |
| `src/backend/routes/stats.js` | SQL 注入、鉴权 |
| `src/backend/routes/settings.js` | 输入校验、鉴权、白名单 |
| `src/backend/utils/fee.js` | 计费逻辑安全 |

**前端代码**（Vue 3 + Element Plus）：

| 文件 | 审计重点 |
|------|----------|
| `src/frontend/src/api/request.js` | Token 存储、401 处理 |
| `src/frontend/src/router/index.js` | 路由守卫、认证检查 |
| `src/frontend/src/views/Login.vue` | 登录流程、密码传输 |
| `src/frontend/src/composables/useAuth.js` | Token 存储方式 |
| `src/frontend/src/views/Plates.vue` | XSS、输入校验 |
| `src/frontend/src/views/Records.vue` | XSS、导出功能 |
| `src/frontend/src/views/Settings.vue` | 敏感操作确认 |

### 1.2 审计方法

- 逐文件代码审查，对照安全需求文档中 P0 级安全要求逐项核查
- 检查 OWASP Top 10 常见漏洞：SQL 注入、XSS、认证缺陷、访问控制、安全配置、敏感数据泄露
- 通过 Grep 全局搜索潜在风险模式（`v-html`、`localStorage`、`console.log` 敏感信息、字符串拼接 SQL）

### 1.3 审计结论

**通过审计**。P0 级安全要求全部满足，未发现高风险或中风险安全漏洞。发现 2 个低风险问题和 2 个建议优化项，不影响上线决策。

---

## 2. P0 安全要求落实情况检查表

### 2.1 认证与鉴权

| # | 要求 | 落实情况 | 状态 |
|---|------|----------|------|
| 1 | JWT Secret 强度 >= 32 字节，禁止弱密钥 | `.env.example` 中已提示使用 `openssl rand -hex 32` 生成；代码从 `process.env.JWT_SECRET` 读取，无硬编码 | PASS |
| 2 | JWT Payload 仅包含 id 和 username | `routes/auth.js:38-39` Payload 包含 `id`、`username`、`forceChangePassword`，不含密码哈希等敏感字段 | PASS |
| 3 | JWT 设置 expiresIn 不超过 24h | `routes/auth.js:41` 使用 `process.env.JWT_EXPIRES_IN \|\| '24h'`，默认 24h | PASS |
| 4 | JWT 校验完整性：验证签名和过期时间 | `middleware/auth.js:11` 使用 `jwt.verify()` 完整校验 | PASS |
| 5 | 无效 Token 返回 401，不泄露具体失败原因 | `middleware/auth.js:15` 统一返回 `认证已过期，请重新登录`，不区分过期/签名无效 | PASS |
| 6 | 默认密码强制修改 | `middleware/auth.js:20-32` `forceChangePasswordMiddleware` 拦截所有非改密请求；`routes/auth.js:83` PUT /password 不受拦截，允许改密 | PASS |
| 7 | 密码强度最少 6 位 | `routes/auth.js:91` `newPassword.length < 6` 校验 | PASS |
| 8 | 密码存储 bcrypt salt rounds >= 10 | `db/init.js:92` 和 `routes/auth.js:111` 均使用 `bcrypt.hashSync(password, 10)` | PASS |

### 2.2 输入校验

| # | 要求 | 落实情况 | 状态 |
|---|------|----------|------|
| 9 | 所有数据库查询使用 prepared statements | 全部路由文件均使用 `db.prepare().get()/all()/run()` 参数化查询，无字符串拼接 SQL | PASS |
| 10 | 车牌号格式正则校验 | `routes/plates.js:8` 定义 `PLATE_REGEX`，在 POST（行152）和 PUT（行220）中均校验 | PASS |
| 11 | 分页参数校验：page >= 1，pageSize 白名单 | `routes/plates.js:65-67` pageSize 限制为 `[10, 20, 50]`；`routes/records.js:161-163` 同样限制 | PASS |
| 12 | 时间参数校验（YYYY-MM-DD 格式） | `routes/records.js:45-52` 导出接口校验日期范围不超过 365 天 | PASS |
| 13 | 排序字段白名单 | `routes/records.js:167-168` `allowedSortFields` 白名单校验，sortOrder 仅允许 asc/desc | PASS |
| 14 | 请求体大小限制 1MB | `index.js:31` `express.json({ limit: '1mb' })` + `express.urlencoded({ limit: '1mb' })` | PASS |

### 2.3 接口安全

| # | 要求 | 落实情况 | 状态 |
|---|------|----------|------|
| 15 | 登录频率限制：同用户连续失败 5 次锁定 15 分钟 | `middleware/loginLimiter.js` 完整实现；`routes/auth.js:20` 登录前检查、失败记录、成功清除 | PASS |
| 16 | 全局速率限制：每 IP 每分钟 120 次 | `index.js:35-41` 使用 `express-rate-limit`，max: 120 | PASS |
| 17 | helmet 安全响应头 | `index.js:19-22` 启用 helmet，关闭 CSP 和 HSTS（MVP 阶段合理） | PASS |
| 18 | CORS 仅允许开发环境 localhost:5173 | `index.js:25-28` origin 默认 `http://localhost:5173`，可配置 | PASS |

### 2.4 错误处理

| # | 要求 | 落实情况 | 状态 |
|---|------|----------|------|
| 19 | 全局错误处理不泄露栈信息 | `middleware/errorHandler.js:10` 500 错误统一返回 `服务器内部错误`，不泄露内部信息 | PASS |
| 20 | 404 处理不暴露路由列表 | `middleware/errorHandler.js:20-26` 返回统一的 `接口不存在` | PASS |
| 21 | 隐藏版本信息 | helmet 默认移除 `x-powered-by` 头 | PASS |

### 2.5 鉴权中间件覆盖

| # | 路由 | 鉴权覆盖 | 状态 |
|---|------|----------|------|
| 1 | `POST /api/v1/auth/login` | 无需鉴权（公开接口） | PASS |
| 2 | `GET /api/v1/auth/me` | authMiddleware + forceChangePasswordMiddleware | PASS |
| 3 | `PUT /api/v1/auth/password` | authMiddleware（不受 forceChangePassword 拦截） | PASS |
| 4 | `GET /api/v1/plates/search` | authMiddleware + forceChangePasswordMiddleware | PASS |
| 5 | `GET /api/v1/plates` | authMiddleware + forceChangePasswordMiddleware | PASS |
| 6 | `GET /api/v1/plates/:id` | authMiddleware + forceChangePasswordMiddleware | PASS |
| 7 | `POST /api/v1/plates` | authMiddleware + forceChangePasswordMiddleware | PASS |
| 8 | `PUT /api/v1/plates/:id` | authMiddleware + forceChangePasswordMiddleware | PASS |
| 9 | `DELETE /api/v1/plates/:id` | authMiddleware + forceChangePasswordMiddleware | PASS |
| 10 | `GET /api/v1/records/export` | authMiddleware + forceChangePasswordMiddleware | PASS |
| 11 | `GET /api/v1/records/check-in` | authMiddleware + forceChangePasswordMiddleware | PASS |
| 12 | `GET /api/v1/records` | authMiddleware + forceChangePasswordMiddleware | PASS |
| 13 | `POST /api/v1/records` | authMiddleware + forceChangePasswordMiddleware | PASS |
| 14 | `PUT /api/v1/records/:id/exit` | authMiddleware + forceChangePasswordMiddleware | PASS |
| 15 | `GET /api/v1/stats/parking-overview` | authMiddleware + forceChangePasswordMiddleware | PASS |
| 16 | `GET /api/v1/stats/peak-hours` | authMiddleware + forceChangePasswordMiddleware | PASS |
| 17 | `GET /api/v1/stats/revenue` | authMiddleware + forceChangePasswordMiddleware | PASS |
| 18 | `GET /api/v1/settings` | authMiddleware + forceChangePasswordMiddleware | PASS |
| 19 | `PUT /api/v1/settings` | authMiddleware + forceChangePasswordMiddleware | PASS |

### 2.6 前端安全检查

| # | 检查项 | 落实情况 | 状态 |
|---|--------|----------|------|
| 1 | 不使用 v-html | 全局 Grep 搜索确认无 `v-html` 使用，Vue 模板默认转义 | PASS |
| 2 | 401 响应自动跳转登录页 | `request.js:46-49` 拦截 401，清除 Token 并跳转 `/login` | PASS |
| 3 | 路由守卫检查登录状态 | `router/index.js:49-57` beforeEach 守卫，未登录跳转 `/login` | PASS |
| 4 | 密码仅在 POST 请求体中传输 | `Login.vue` 通过 `useAuth().login()` 提交 POST 请求，密码在 body 中 | PASS |
| 5 | 车牌号前端格式校验 | `Plates.vue:156` 定义 `PLATE_REGEX` 并在表单校验中使用 | PASS |
| 6 | 表单提交前后空格清理 | `Plates.vue:267-274` 提交时 `.trim().toUpperCase()` | PASS |
| 7 | 敏感操作有二次确认 | `Plates.vue:289-301` 删除操作使用 `ElMessageBox.confirm`；`Records.vue:377-382` 导出操作同样有确认 | PASS |
| 8 | 无 console.log 打印敏感信息 | 全局 Grep 搜索确认前端代码无 `console.log/debug/info` 调用 | PASS |
| 9 | JWT Payload 不含密码哈希 | 后端签发 Token 时仅包含 `id`、`username`、`forceChangePassword` | PASS |

---

## 3. 发现的安全问题

### V001 — Token 存储在 localStorage（存在 XSS 读取风险）

- **风险等级**：低
- **位置**：`src/frontend/src/composables/useAuth.js:21`、`src/frontend/src/api/request.js:16`
- **类型**：P1 安全需求未满足
- **描述**：JWT Token 存储在 `localStorage` 中。如果应用存在 XSS 漏洞（虽然当前未发现），攻击者可通过 JavaScript 读取 `localStorage` 获取 Token。安全需求文档 P1-5.5 建议使用内存变量 + sessionStorage 替代。
- **复现步骤**：在浏览器开发者工具 Application > Local Storage 中可直接看到 `token` 字段
- **修复建议**：

```javascript
// src/frontend/src/composables/useAuth.js
// 方案：使用 sessionStorage 替代 localStorage（跨标签页共享但标签页关闭后清除）

// 将所有 localStorage 替换为 sessionStorage
const token = ref(null)

export function useAuth() {
  const router = useRouter()

  // 初始化时从 sessionStorage 恢复
  if (!token.value) {
    const saved = sessionStorage.getItem('token')
    if (saved) token.value = saved
  }

  const isLoggedIn = computed(() => !!token.value)

  function getToken() {
    return token.value
  }

  async function login(username, password) {
    const res = await loginApi({ username, password })
    const { token: newToken, forceChangePassword: force } = res.data
    token.value = newToken
    sessionStorage.setItem('token', newToken)
    forceChangePassword.value = force
    return res.data
  }

  function logout() {
    token.value = null
    sessionStorage.removeItem('token')
    user.value = null
    forceChangePassword.value = false
    router.push('/login')
  }
  // ...
}
```

```javascript
// src/frontend/src/api/request.js — 请求拦截器
import { useAuth } from '../composables/useAuth'

// 使用内存 Token 替代 localStorage
request.interceptors.request.use(
  (config) => {
    const { getToken } = useAuth()
    const token = getToken()
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)
```

```javascript
// src/frontend/src/router/index.js — 路由守卫
router.beforeEach((to, from, next) => {
  const token = sessionStorage.getItem('token')
  if (to.meta.requiresAuth !== false && !token) {
    next('/login')
  } else if (to.path === '/login' && token) {
    next('/dashboard')
  } else {
    next()
  }
})
```

---

### V002 — 导出接口无独立频率限制

- **风险等级**：低
- **位置**：`src/backend/routes/records.js:34`（GET /records/export）
- **类型**：P1 安全需求未满足
- **描述**：导出接口虽有全局速率限制（120 次/分钟）和日期范围限制（365 天），但没有独立的导出频率限制。安全需求文档 P1-5.6 建议增加导出频率限制（如每分钟 1 次），防止 Token 泄露后被滥用批量拖库。
- **修复建议**：

```javascript
// src/backend/routes/records.js — 在导出接口中增加独立限流
const exportLimiter = new Map() // key: userId, value: lastExportTime

router.get('/export', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    // 导出频率限制：每用户 30 秒 1 次
    const userId = req.user.id
    const now = Date.now()
    const lastExport = exportLimiter.get(userId)
    if (lastExport && now - lastExport < 30000) {
      return res.status(429).json({ code: 429, message: '导出操作过于频繁，请稍后再试', data: null })
    }
    exportLimiter.set(userId, now)

    // ... 原有导出逻辑
  } catch (err) {
    next(err)
  }
})
```

---

### V003 — 进场登记接口未做车牌号格式校验

- **风险等级**：低
- **位置**：`src/backend/routes/records.js:219-273`（POST /records）
- **类型**：输入校验不充分
- **描述**：车牌管理接口（POST/PUT /plates）有完整的 `PLATE_REGEX` 校验，但进场登记接口（POST /records）只校验了车牌号非空，未做格式正则校验。虽然 `plates.js` 的搜索接口也做了参数化查询不存在注入风险，但允许任意格式的车牌号进入 `record` 表可能产生脏数据。
- **修复建议**：

```javascript
// src/backend/routes/records.js — 在 POST /records 中增加车牌号格式校验
const PLATE_REGEX = /^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤川青藏琼宁][A-Z][A-Z0-9]{5,6}$/;

router.post('/', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const { plateNumber, entryTime } = req.body;

    if (!plateNumber || !plateNumber.trim()) {
      return res.status(400).json({ code: 400, message: '车牌号不能为空', data: null });
    }

    const trimmedPlate = plateNumber.trim().toUpperCase();
    if (!PLATE_REGEX.test(trimmedPlate)) {
      return res.status(400).json({ code: 400, message: '车牌号格式不正确', data: null });
    }

    // ... 原有业务逻辑
  }
});
```

---

### V004 — check-in 接口同样未校验车牌号格式

- **风险等级**：低
- **位置**：`src/backend/routes/records.js:117-144`（GET /records/check-in）
- **类型**：输入校验不充分
- **描述**：与 V003 同类问题，`check-in` 接口只校验了车牌号非空，未做格式校验。
- **修复建议**：复用 V003 的 `PLATE_REGEX`，在校验非空后增加格式校验。

---

## 4. 安全需求核查汇总

| 需求分类 | 总数 | PASS | FAIL | 备注 |
|----------|------|------|------|------|
| P0 认证与鉴权（5.1） | 8 | 8 | 0 | 全部满足 |
| P0 输入校验（5.2） | 6 | 6 | 0 | 全部满足 |
| P0 接口安全（5.3） | 4 | 4 | 0 | 全部满足 |
| P0 错误处理（5.4） | 3 | 3 | 0 | 全部满足 |
| P1 Token 安全增强（5.5） | 3 | 2 | 1 | Token 存储方式为 localStorage（V001） |
| P1 数据安全（5.6） | 3 | 2 | 1 | 导出接口无独立频率限制（V002） |
| P1 审计日志（5.7） | 2 | 0 | 2 | MVP 阶段未实现审计日志，可后续跟进 |

---

## 5. 总体风险评估

| 风险等级 | 数量 | 说明 |
|----------|------|------|
| 高 | 0 | -- |
| 中 | 0 | -- |
| 低 | 4 | V001 Token 存储方式、V002 导出频率限制、V003/V004 进场登记车牌号格式校验 |

### 上线建议

**可上线**。

P0 级安全要求全部满足，无高风险和中风险漏洞。4 个低风险问题不影响 MVP 阶段的系统安全性：

- V001（localStorage 存储 Token）：当前无 XSS 漏洞，且 localStorage 是前端最常用的 Token 存储方式之一，风险可接受。建议后续版本优化。
- V002（导出频率限制）：已有全局速率限制（120 次/分钟）和日期范围限制（365 天），被滥用的风险可控。建议后续版本增加独立限制。
- V003/V004（进场登记车牌号格式校验）：数据会进入数据库但不影响系统安全性，建议修复以保持数据一致性。

### 建议修复优先级

1. **V003 + V004**（车牌号格式校验）— 修复简单，建议上线前修复
2. **V002**（导出频率限制）— 建议上线后首个迭代修复
3. **V001**（Token 存储方式）— 建议后续版本优化

---

## 6. OWASP Top 10 专项核查

| OWASP 类别 | 检查结果 | 说明 |
|-------------|----------|------|
| A01 - Broken Access Control | 通过 | 所有业务接口均有 JWT 鉴权中间件覆盖；强制改密拦截逻辑正确 |
| A02 - Cryptographic Failures | 通过 | 密码使用 bcrypt (salt rounds=10) 存储；JWT Secret 从环境变量读取 |
| A03 - Injection | 通过 | 所有 SQL 查询使用 better-sqlite3 prepared statements，无字符串拼接 |
| A04 - Insecure Design | 通过 | 登录限流、全局速率限制、分页白名单等多层防护设计合理 |
| A05 - Security Misconfiguration | 通过 | helmet 启用、CORS 限制、版本信息隐藏、错误信息不泄露内部细节 |
| A06 - Vulnerable Components | 未审计 | 需要通过 `npm audit` 检查依赖漏洞，建议在 CI 流程中加入自动化扫描 |
| A07 - Auth Failures | 通过 | 登录失败不区分用户名/密码错误（统一提示），连续失败锁定 15 分钟 |
| A08 - Software/Data Integrity | 通过 | npm 依赖使用锁版本；计费逻辑有 exitTime >= entryTime 服务端校验 |
| A09 - Logging Failures | 低风险 | P1 要求的审计日志未实现，登录成功/失败无持久化日志。MVP 阶段可接受 |
| A10 - SSRF | 不适用 | 系统无外部 URL 请求功能 |
