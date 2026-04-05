# 按车牌登记出场设计

**目标**

将“登记出场”从记录表单条操作改为独立流程，支持在记录页按车牌号完成出场登记。

**现状**

- 前端仅支持在 [Records.vue](/Users/zouxinyin/data/vibe-coding-101/002vehicle-plate-management/src/frontend/src/views/Records.vue) 的单条记录上点击“登记出场”
- 后端仅支持 `PUT /api/v1/records/{record_id}/exit`
- 系统已具备“检查车牌是否在场”的接口能力

**设计决策**

1. 前端工具栏新增独立“登记出场”按钮，与“登记进场”并排
2. 出场弹窗改为录入车牌号，再展示该车牌当前在场记录信息
3. 记录表格移除逐条“登记出场”入口，避免旧流程继续暴露
4. 后端新增按车牌出场接口，先校验该车牌是否存在 `status=in` 记录

**接口调整**

- 保留已有 `GET /api/v1/records/check-in`
- 新增 `POST /api/v1/records/exit`
- 请求体：
  - `plateNumber`
  - `exitTime`（可选）

**错误处理**

- 车牌号为空：返回 `400`
- 车牌当前无在场记录：返回 `404`
- 出场时间早于进场时间：返回 `400`

**测试策略**

- 后端新增 pytest 用例：
  - 按车牌成功出场
  - 车牌未入场时拒绝出场
- 前端通过构建验证页面改动无编译错误
