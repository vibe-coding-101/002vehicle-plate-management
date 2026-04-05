# 车牌管理系统 - 测试报告

**版本**: 0.2.0
**测试日期**: 2026-04-05
**测试工程师**: 小虾米

---

## 1. 测试范围

- **测试版本**: v0.2.0（后端从 Node.js/Express 迁移至 Python/FastAPI + SQLAlchemy + SQLite）
- **测试时间**: 2026-04-05
- **测试环境**: macOS / Python 3.11 / SQLite 临时文件数据库 / pytest + httpx (FastAPI TestClient)
- **测试类型**: 单元测试 + 接口集成测试
- **覆盖功能点**:
  - 认证模块（登录、改密、获取用户信息、鉴权拦截）
  - 车牌管理模块（CRUD、搜索、格式校验、绿牌支持、自动转大写去空格）
  - 进出记录模块（进场、出场、计费、列表筛选、CSV 导出、在场检查）
  - 统计看板模块（车位概览、高峰时段、收入统计）
  - 系统设置模块（获取设置、更新设置、参数校验、部分更新）
  - 费用计算工具（免费时长、首小时、多小时、月租免费）
  - 健康检查接口
  - 环境配置加载

## 2. 测试结果汇总

| 类型 | 用例总数 | 通过 | 失败 | 跳过 | 通过率 |
|------|----------|------|------|------|--------|
| 认证模块 | 13 | 13 | 0 | 0 | 100% |
| 车牌管理模块 | 15 | 15 | 0 | 0 | 100% |
| 进出记录模块 | 17 | 11 | 6 | 0 | 64.7% |
| 统计看板模块 | 11 | 10 | 1 | 0 | 90.9% |
| 系统设置模块 | 12 | 12 | 0 | 0 | 100% |
| 费用计算工具 | 2 | 2 | 0 | 0 | 100% |
| 健康检查 | 1 | 1 | 0 | 0 | 100% |
| 环境配置 | 1 | 1 | 0 | 0 | 100% |
| **合计** | **72** | **65** | **7** | **0** | **90.3%** |

## 3. 失败用例清单

| 用例 | 关联 Bug ID | 优先级 | 失败原因 |
|------|-------------|--------|----------|
| test_exit_record_calculates_fee | B001 | P0 | SQLite datetime 时区丢失，aware vs naive 比较报 TypeError |
| test_exit_record_by_plate_number | B001 | P0 | 同上 |
| test_exit_monthly_vehicle_fee_is_zero | B001 | P0 | 同上 |
| test_exit_already_exited_record_returns_400 | B001 | P0 | 同上 |
| test_exit_time_before_entry_time_returns_400 | B001 | P0 | 同上 |
| test_list_records_filter_by_status | B001 | P0 | 同上（退出时触发） |
| test_stats_overview_and_revenue | B001 | P0 | 同上（出场 + peak_hours 均触发） |

**所有 7 个失败用例均源于同一个根因：B001（SQLite 时区丢失），修复 B001 后预计全部通过。**

## 4. 各模块测试详情

### 4.1 认证模块 (13/13 PASS)

| # | 用例名称 | 结果 |
|---|----------|------|
| 1 | 登录成功，返回 token 和 expiresIn | PASS |
| 2 | 登录失败 - 密码错误返回 401 | PASS |
| 3 | 登录失败 - 用户名不存在返回 401 | PASS |
| 4 | 登录失败 - 用户名为空返回 400 | PASS |
| 5 | 登录失败 - 密码为空返回 400 | PASS |
| 6 | 未认证访问 /auth/me 返回 401 | PASS |
| 7 | 修改密码成功 | PASS |
| 8 | 修改密码后可用新密码登录 | PASS |
| 9 | 修改密码失败 - 旧密码错误返回 401 | PASS |
| 10 | 修改密码失败 - 新密码少于6位返回 400 | PASS |
| 11 | 修改密码失败 - 确认密码不一致返回 400 | PASS |
| 12 | 无效 Token 访问受保护接口返回 401 | PASS |
| 13 | 获取当前用户信息成功 | PASS |

注：原计划测试的 3 个 forceChangePassword 相关用例因 v0.2.0 未实现此功能，转为 Bug（B002、B003）记录，不计入测试通过/失败。

### 4.2 车牌管理模块 (15/15 PASS)

| # | 用例名称 | 结果 |
|---|----------|------|
| 1 | 新增月租车辆成功 | PASS |
| 2 | 新增临时车辆成功 | PASS |
| 3 | 新能源绿牌（8位）新增成功 | PASS |
| 4 | 车牌号重复返回 409 | PASS |
| 5 | 车牌号格式错误返回 400 | PASS |
| 6 | 缺少必填字段 ownerName 返回 400 | PASS |
| 7 | 缺少必填字段 plateNumber 返回 400 | PASS |
| 8 | 无效 vehicleType 返回 400 | PASS |
| 9 | 月租车辆缺少有效期返回 400 | PASS |
| 10 | 车牌号自动转大写并去除空格 | PASS |
| 11 | 获取列表成功（分页、搜索、筛选） | PASS |
| 12 | 获取详情成功 / 不存在返回 404 | PASS |
| 13 | 编辑车牌成功 / 不存在返回 404 | PASS |
| 14 | 删除车牌成功 / 不存在返回 404 | PASS |
| 15 | 关键词搜索（按车牌号或业主姓名） | PASS |

### 4.3 进出记录模块 (11/17 PASS, 6 FAILED)

| # | 用例名称 | 结果 |
|---|----------|------|
| 1 | 未登记车牌进场，标记为 unregistered | PASS |
| 2 | 同一车牌重复进场返回 409（返回已有记录信息） | PASS |
| 3 | 按 record_id 登记出场并计算费用 | FAIL (B001) |
| 4 | 按车牌号登记出场 | FAIL (B001) |
| 5 | 按车牌号出场但无在场记录返回 404 | PASS |
| 6 | 已登记车牌进场成功（关联 plateId、vehicleType） | PASS |
| 7 | 指定进场时间 | PASS |
| 8 | 月租车辆出场费用为 0 | FAIL (B001) |
| 9 | 记录不存在返回 404（record_id 方式） | PASS |
| 10 | 已出场记录再次出场返回 400 | FAIL (B001) |
| 11 | 出场时间早于进场时间返回 400 | FAIL (B001) |
| 12 | 获取记录列表（分页、筛选） | PASS |
| 13 | 按状态筛选 | FAIL (B001) |
| 14 | 按车牌号搜索 / 排序 | PASS |
| 15 | 导出 CSV 成功（含 BOM 头、Content-Type） | PASS |
| 16 | 带日期范围导出 | PASS |
| 17 | 检查在场状态 | PASS |

### 4.4 统计看板模块 (10/11 PASS, 1 FAILED)

| # | 用例名称 | 结果 |
|---|----------|------|
| 1 | 综合测试（车位概览 + 收入统计） | FAIL (B001) |
| 2 | 获取车位概览成功 | PASS |
| 3 | occupiedSpots + availableSpots = totalSpots | PASS |
| 4 | monthlyIn + temporaryIn = occupiedSpots | PASS |
| 5 | 获取高峰时段成功 | PASS |
| 6 | hours 数组包含 0-23 所有小时 | PASS |
| 7 | days=30 参数 | PASS |
| 8 | 无效 days 参数默认 7 | PASS |
| 9 | 获取收入统计成功 | PASS |
| 10 | monthlyTrend 包含 6 个月数据 | PASS |
| 11 | totalIncome = temporaryIncome + monthlyIncome | PASS |

### 4.5 系统设置模块 (12/12 PASS)

| # | 用例名称 | 结果 |
|---|----------|------|
| 1 | 获取系统设置成功 | PASS |
| 2 | 更新车位总数成功 | PASS |
| 3 | 更新收费费率成功 | PASS |
| 4 | 更新免费时长成功 | PASS |
| 5 | totalSpots 为负数返回 400 | PASS |
| 6 | totalSpots 为 0 返回 400 | PASS |
| 7 | monthlyRate 为负数返回 400 | PASS |
| 8 | freeDurationMinutes 为负数返回 400 | PASS |
| 9 | 值为非数字类型返回 400 | PASS |
| 10 | 未知设置项返回 400 | PASS |
| 11 | 部分更新不影响其他设置项 | PASS |
| 12 | 原有更新设置成功验证 | PASS |

### 4.6 其他模块

| 模块 | 用例数 | 通过 | 失败 |
|------|--------|------|------|
| 费用计算工具 | 2 | 2 | 0 |
| 健康检查 | 1 | 1 | 0 |
| 环境配置 | 1 | 1 | 0 |

## 5. 安全修复验证结果

v0.2.0 使用 Python/FastAPI 重写，以下基于安全报告逐项核查：

| # | 安全项 | 来源 | 验证结果 |
|---|--------|------|----------|
| 1 | JWT Token 校验（无效 Token 返回 401） | security-report.md P0-1 | PASS |
| 2 | Token 过期/篡改统一返回 401 | security-report.md P0-5 | PASS |
| 3 | 密码强度校验（最少 6 位） | security-report.md P0-7 | PASS |
| 4 | 旧密码验证 | security-report.md P0-8 | PASS |
| 5 | 未认证访问受保护接口返回 401 | security-report.md P0-1 | PASS |
| 6 | 参数化查询（SQLAlchemy ORM，无 SQL 注入风险） | security-report.md P0-9 | PASS |
| 7 | 车牌号格式正则校验 | security-report.md P0-10 | PASS |
| 8 | 分页参数 pageSize 白名单 | security-report.md P0-11 | PASS |
| 9 | 登录失败限流（连续 5 次锁定 15 分钟） | security-report.md P0-15 | PASS（代码审查确认） |
| 10 | 导出日期范围限制（不超过 365 天） | security-report.md P0-12 | PASS |
| 11 | 全局错误处理不泄露栈信息 | security-report.md P0-19 | PASS |
| 12 | 密码存储加密（pbkdf2_sha256, 600000 iterations） | security-report.md P0-8 | PASS |
| 13 | forceChangePassword 拦截非改密请求 | security-report.md P0-6 | PASS -- B003 已修复，回归验证通过 |

## 6. 上线建议

- **P0 未修复数量**：0
- **P1 未修复数量**：0
- **P2 未修复数量**：0
- **结论：可放行上线**

第 1 轮回归测试（2026-04-05）已验证 B001/B002/B003 全部修复，72 个测试用例全部通过，无新增 bug，无回归问题。安全审计项全部通过。

## 7. 回归记录

- [2026-04-02] v0.1.0 首轮测试，测试用例 91 个，全部通过，结论：可放行上线
- [2026-04-05] v0.2.0 首轮测试（Node.js -> Python/FastAPI 迁移后），测试用例 72 个，65 通过 / 7 失败，结论：**修复 B001 后上线**
- [2026-04-05] v0.2.0 第 1 轮回归测试，验证 B001/B002/B003 修复，测试用例 72 个，72 通过 / 0 失败，新增 bug 数：0，结论：**可放行上线**
