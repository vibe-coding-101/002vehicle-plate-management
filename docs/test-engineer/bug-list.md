# 车牌管理系统 - Bug 清单

**版本**: 0.2.0
**日期**: 2026-04-05
**测试工程师**: 小虾米

---

## Bug 清单

| ID | 标题 | 优先级 | 状态 | 负责角色 |
|----|------|--------|------|----------|
| B001 | SQLite datetime 时区丢失导致出场/统计接口全部崩溃 | P0 | 已修复 | 后端工程师 |
| B002 | 登录接口不返回 forceChangePassword 字段 | P2 | 已修复 | 后端工程师 |
| B003 | v0.2.0 未实现 forceChangePassword 拦截中间件 | P2 | 已修复 | 后端工程师 |

## Bug 详情

### B001 -- SQLite datetime 时区丢失导致出场登记和统计接口崩溃

- 优先级：P0
- 负责角色：后端工程师
- 状态：已修复
- 复现步骤：
  1. 创建一条指定 entryTime 的进场记录（如 `2026-04-02T08:00:00.000Z`）
  2. 调用 `PUT /api/v1/records/{id}/exit` 登记出场，传入 exitTime（如 `2026-04-02T11:30:00.000Z`）
  3. 服务端返回 500，日志报 `TypeError: can't compare offset-naive and offset-aware datetimes`
- 期望行为：正常计算停留时长和费用，返回 200
- 实际行为：返回 500，`records_service.py:221` 行 `exit_time_value < record.entry_time` 比较时抛出 TypeError
- 根因分析：
  - `parse_datetime()` 返回 timezone-aware datetime（带 UTC 时区信息）
  - 写入 SQLite 后，时区信息丢失，读回时变为 naive datetime（无时区）
  - 当 aware 的 `exit_time_value` 与 naive 的 `record.entry_time` 做比较运算时，Python 抛出 TypeError
- 影响范围：
  - `PUT /api/v1/records/{id}/exit` -- 按 ID 出场登记
  - `POST /api/v1/records/exit` -- 按车牌号出场登记
  - `GET /api/v1/stats/parking-overview` -- 统计概览（因 `peak_hours` 中 `row.entry_time.astimezone(UTC)` 也会触发）
  - `GET /api/v1/stats/peak-hours` -- 高峰时段（同上）
  - 所有涉及已入库时间与用户传入时间做比较/运算的场景
- 关联接口/页面：
  - `app/services/records_service.py:221`（`_apply_exit_to_record` 函数）
  - `app/services/stats_service.py:47`（`peak_hours` 函数）
  - `app/core/dates.py:10-17`（`parse_datetime` 函数）
- 修复建议：
  1. 在 `records_service.py:_apply_exit_to_record` 中，从数据库读回的 `record.entry_time` 需要补上时区信息：`record.entry_time = record.entry_time.replace(tzinfo=UTC) if record.entry_time.tzinfo is None else record.entry_time`
  2. 在 `stats_service.py:peak_hours` 中同理处理
  3. 或者在 SQLAlchemy 模型层面统一处理：自定义 column type，确保从 SQLite 读回时自动补 UTC 时区
- 备注：此 bug 影响面广，阻塞所有涉及出场的业务流程，必须优先修复

---

### B002 -- 登录接口不返回 forceChangePassword 字段

- 优先级：P2
- 负责角色：后端工程师
- 状态：已修复
- 复现步骤：
  1. 调用 `POST /api/v1/auth/login`，传入正确用户名密码
  2. 查看响应 data 字段
- 期望行为：`data` 中包含 `forceChangePassword` 布尔字段，前端据此判断是否跳转改密页面（参考 api-spec.md 1.1）
- 实际行为：`data` 仅返回 `{"token": "...", "expiresIn": 86400}`，缺少 `forceChangePassword`
- 关联接口：`app/services/auth_service.py:23`（`login` 函数返回值）
- 备注：v0.1.0（Node.js 版本）有此字段，v0.2.0 迁移时遗漏

---

### B003 -- v0.2.0 未实现 forceChangePassword 拦截中间件

- 优先级：P2
- 负责角色：后端工程师
- 状态：已修复
- 复现步骤：
  1. 将管理员 `force_change_pwd` 设为 True
  2. 登录获取 token
  3. 用该 token 访问业务接口（如 `GET /api/v1/plates`）
- 期望行为：返回 403，提示需先修改密码（参考 api-spec.md 和 security-report.md P0-6）
- 实际行为：正常返回 200，业务接口不受限制
- 关联接口：
  - `app/dependencies/auth.py`（仅有 `get_current_user`，无强制改密拦截）
  - `app/db/init_db.py:29`（默认 `force_change_pwd=False`）
- 备注：
  - v0.1.0 有完整的 `forceChangePasswordMiddleware` 实现
  - v0.2.0 迁移时遗漏了此中间件
  - 此功能属于安全报告 P0 级要求（security-report.md 第 6 项）
  - 当前默认 `force_change_pwd=False`，所以日常使用不受影响，但首次登录强制改密的安全策略未生效
