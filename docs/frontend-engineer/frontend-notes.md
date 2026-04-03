# 车牌管理系统 - 前端开发说明

**版本**: 0.1.0
**日期**: 2026-04-02
**作者**: 小虾米（前端工程师）

---

## 1. 环境要求

- Node.js >= 18.0.0
- 包管理器: npm

## 2. 本地启动

```bash
# 进入前端目录
cd src/frontend

# 安装依赖
npm install

# 配置环境变量
cp .env.example .env
# 编辑 .env，将 VITE_API_BASE_URL 替换为实际后端地址

# 启动开发服务器
npm run dev

# 构建生产包
npm run build
```

## 3. 目录说明

| 目录/文件 | 说明 |
|-----------|------|
| src/views/ | 页面级组件，与路由一一对应 |
| src/components/ | 跨页面复用的基础组件（预留） |
| src/composables/ | 组合式函数，当前包含 useAuth（认证状态管理） |
| src/api/ | Axios 请求封装，按模块与后端接口对应 |
| src/router/ | Vue Router 路由配置 + 导航守卫 |
| src/styles/ | 全局样式与 Element Plus 主题覆盖 |
| src/assets/ | 静态资源（预留） |

## 4. 环境变量说明

| 变量名 | 说明 | 示例 |
|--------|------|------|
| VITE_API_BASE_URL | 后端 API 地址 | http://localhost:3000/api/v1 |

## 5. 已实现页面清单

| 页面 | 路由 | 对应原型图 | 状态 |
|------|------|------------|------|
| 登录页 | /login | login.html | ✅ 完成 |
| 统计看板 | /dashboard | dashboard.html | ✅ 完成 |
| 车牌管理 | /plates | plates.html | ✅ 完成 |
| 进出记录 | /records | records.html | ✅ 完成 |
| 系统设置 | /settings | settings.html | ✅ 完成 |
| 主布局 | / | - | ✅ 完成 |

## 6. 技术选型

| 技术 | 版本 | 用途 |
|------|------|------|
| Vue 3 | ^3.4 | 框架（Composition API + script setup） |
| Vite | ^5.2 | 构建工具 |
| Element Plus | ^2.6 | UI 组件库（中文语言包） |
| ECharts | ^5.5 | 图表（看板页折线图、柱状图） |
| Axios | ^1.6 | HTTP 请求 |
| Vue Router | ^4.3 | 路由管理 |

## 7. 功能实现说明

- 登录页：表单验证、登录/强制改密对话框
- 统计看板：3 概览卡片 + ECharts 高峰时段折线图 + 收入柱状图，30 秒自动刷新
- 车牌管理：搜索、新增/编辑弹窗（车牌号格式校验）、删除二次确认、分页
- 进出记录：多条件筛选、登记进场（自动补全车牌）、登记出场（自动计算费用）、导出 CSV、分页
- 系统设置：基础设置（车位总数/免费时长）、收费标准、修改密码

## 8. 变更记录
- [2026-04-02] [新增] 完成全部 5 个页面 + 登录页 + 主布局组件实现
