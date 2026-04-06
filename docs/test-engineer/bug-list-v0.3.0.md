## Bug 清单 — v0.3.0

| ID | 标题 | 优先级 | 状态 | 负责角色 |
|----|------|--------|------|----------|
| B001 | records_service 引用已移除的 plate.vehicle_type 导致创建在场记录崩溃 | P0 | 待修复 | 后端工程师 |
| B002 | stats_service 引用已移除的 Plate.vehicle_type 和 Plate.monthly_start 导致统计接口崩溃 | P0 | 待修复 | 后端工程师 |
| B003 | settings_service 对未知 key 的处理逻辑变更未同步更新测试 | P2 | 待确认 | 后端工程师 |

## Bug 详情

### B001 — records_service 引用已移除的 plate.vehicle_type 导致创建在场记录崩溃
- 优先级：P0
- 负责角色：后端工程师
- 状态：待修复
- 复现步骤：
  1. 先通过 `/api/v1/plates` 创建一个车牌记录（如 京A12345）
  2. 调用 `POST /api/v1/records` 创建在场记录，`plateNumber` 传入已注册的车牌号
  3. 服务端抛出 `AttributeError: 'Plate' object has no attribute 'vehicle_type'`
- 期望行为：创建在场记录时，应根据 Plate 是否存在决定 vehicle_type，不再依赖 Plate.vehicle_type 字段（该字段已在 v0.3.0 移除）
- 实际行为：`records_service.py:202` 执行 `plate.vehicle_type if plate else "unregistered"` 时崩溃
- 关联接口：`POST /api/v1/records`
- 影响范围：以下测试失败：
  - `test_records.py::test_create_record_with_registered_plate`
  - `test_records.py::test_exit_monthly_vehicle_fee_is_zero`（依赖创建有 registered plate 的记录）
- 备注：修复建议 — 将 `plate.vehicle_type` 替换为基于 `plate.monthly_end` 是否存在来判断，或默认设为 `"registered"`。同时检查 `records_service.py:226` 的 `calculate_fee` 调用中对 `record.vehicle_type` 的依赖。

### B002 — stats_service 引用已移除的 Plate.vehicle_type 和 Plate.monthly_start 导致统计接口崩溃
- 优先级：P0
- 负责角色：后端工程师
- 状态：待修复
- 复现步骤：
  1. 调用 `GET /api/v1/stats/overview` 或 `GET /api/v1/stats/revenue`
  2. 服务端在执行包含 `Plate.vehicle_type` 或 `Plate.monthly_start` 的 SQL 查询时抛出 `AttributeError`
- 期望行为：统计模块应基于新的 Plate 模型字段（如 `monthly_end`、`parking_spot`）进行查询，不再引用已移除的 `vehicle_type` 和 `monthly_start`
- 实际行为：`stats_service.py` 第 66-68 行引用了 `Plate.vehicle_type`、`Plate.monthly_start`、`Plate.monthly_end`，其中 `vehicle_type` 和 `monthly_start` 已不存在
- 关联接口：`GET /api/v1/stats/overview`、`GET /api/v1/stats/revenue`
- 影响范围：以下测试失败：
  - `test_stats.py::test_stats_overview_and_revenue`
  - `test_stats.py::test_parking_overview_type_math`
  - `test_stats.py::test_revenue_success`
  - `test_stats.py::test_revenue_monthly_trend_has_6_months`
  - `test_stats.py::test_revenue_total_equals_sum`
- 备注：`stats_service.py:66` 的 `_monthly_income_for_month` 方法引用了 `Plate.vehicle_type == "monthly"` 和 `Plate.monthly_start`。需重构月租收入计算逻辑，可基于 `Plate.monthly_end` 是否存在来判断月租车辆。

### B003 — settings_service 对未知 key 的处理逻辑变更未同步
- 优先级：P2
- 负责角色：后端工程师
- 状态：待确认
- 复现步骤：
  1. 调用 `PUT /api/v1/settings` 传入 `{"unknownSetting": 100}`
  2. 返回 400，message 为 "请至少提供一个设置项" 而非 "未知设置项"
- 期望行为（旧测试断言）：返回 400 且 message 包含 "未知"
- 实际行为：返回 400 且 message 为 "请至少提供一个设置项"
- 关联接口：`PUT /api/v1/settings`
- 影响范围：`test_settings.py::test_update_settings_unknown_key_returns_400`
- 备注：可能是后端重构了 settings 的白名单校验逻辑——未知 key 被静默过滤后，有效 key 列表为空，触发了 "请至少提供一个设置项" 的错误。这不是严格的 bug，但测试断言需要更新以匹配实际行为。
