# 测试报告 — v0.3.0

## 1. 测试范围
- 测试版本：v0.3.0（后端从 Node.js 重构为 Python FastAPI）
- 测试时间：2026-04-05
- 测试类型：接口测试
- 测试框架：pytest + httpx (FastAPI TestClient)
- 覆盖功能模块：
  - 用户管理（新增）：创建用户、用户列表、角色修改、密码重置
  - 认证（变更）：login 返回 role/forceChangePassword、/auth/me 返回 role、强制改密流程
  - 车牌管理（变更）：全量返回、多字段搜索、排序、车位号、手机号校验、移除 vehicleType
  - 进出记录（已有）：创建/出场记录（部分因 Plate 模型变更而失败）
  - 统计（已有）：概览/收入（因 Plate 模型变更而失败）
  - 设置（已有）：配置读写
  - 费用计算（已有）：月租/临停计费

## 2. 测试结果汇总

| 类型 | 用例总数 | 通过 | 失败 | 跳过 | 通过率 |
|------|----------|------|------|------|--------|
| 认证测试 (test_auth.py) | 18 | 18 | 0 | 0 | 100% |
| 车牌测试 (test_plates.py) | 21 | 21 | 0 | 0 | 100% |
| 用户管理测试 (test_users.py) | 12 | 12 | 0 | 0 | 100% |
| 记录测试 (test_records.py) | 14 | 12 | 2 | 0 | 85.7% |
| 设置测试 (test_settings.py) | 11 | 10 | 1 | 0 | 90.9% |
| 统计测试 (test_stats.py) | 9 | 4 | 5 | 0 | 44.4% |
| 费用测试 (test_fee.py) | 2 | 2 | 0 | 0 | 100% |
| 配置测试 (test_config.py) | 1 | 1 | 0 | 0 | 100% |
| 健康检查 (test_health.py) | 1 | 1 | 0 | 0 | 100% |
| **合计** | **89** | **81** | **8** | **0** | **91.0%** |

## 3. 失败用例清单

| 用例 | 关联 Bug ID | 优先级 |
|------|-------------|--------|
| test_records.py::test_create_record_with_registered_plate | B001 | P0 |
| test_records.py::test_exit_monthly_vehicle_fee_is_zero | B001 | P0 |
| test_stats.py::test_stats_overview_and_revenue | B002 | P0 |
| test_stats.py::test_parking_overview_type_math | B002 | P0 |
| test_stats.py::test_revenue_success | B002 | P0 |
| test_stats.py::test_revenue_monthly_trend_has_6_months | B002 | P0 |
| test_stats.py::test_revenue_total_equals_sum | B002 | P0 |
| test_settings.py::test_update_settings_unknown_key_returns_400 | B003 | P2 |

## 4. 失败原因分析

### 根本原因：Plate 模型重构后关联模块未同步更新

v0.3.0 对 Plate 模型做了以下变更：
- **移除** `vehicle_type` 字段（不再区分月租/临时，所有车牌统一管理）
- **移除** `monthly_start` 字段
- **新增** `parking_spot`（车位号）字段
- **保留** `monthly_end`（到期时间）字段

但以下业务代码仍引用了已移除的字段：

| 文件 | 行号 | 引用 | 影响 |
|------|------|------|------|
| records_service.py | 202 | `plate.vehicle_type` | 创建已注册车牌的在场记录时崩溃 |
| stats_service.py | 66 | `Plate.vehicle_type` | 月租收入统计崩溃 |
| stats_service.py | 67 | `Plate.monthly_start` | 月租收入统计崩溃 |

## 5. 上线建议
- P0 未修复数量：2（B001、B002）
- P1 未修复数量：0
- P2 未修复数量：1（B003）
- **结论：暂缓上线** — records 和 stats 模块因 Plate 模型变更未同步导致运行时崩溃，属于回归缺陷，需后端工程师修复后重新执行回归测试。
