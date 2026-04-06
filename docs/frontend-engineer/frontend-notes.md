# 车牌管理系统 - 前端开发说明

**版本**: 0.3.0
**日期**: 2026-04-05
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
| src/composables/ | 组合式函数，当前包含 useAuth（认证状态 + 角色管理） |
| src/api/ | Axios 请求封装，按模块与后端接口对应 |
| src/router/ | Vue Router 路由配置 + 导航守卫（含角色权限控制） |
| src/styles/ | 全局样式与 Element Plus 主题覆盖 |
| src/assets/ | 静态资源（预留） |

## 4. 环境变量说明

| 变量名 | 说明 | 示例 |
|--------|------|------|
| VITE_API_BASE_URL | 后端 API 地址 | http://localhost:8000/api/v1 |

## 5. 已实现页面清单

| 页面 | 路由 | 对应原型图 | 状态 |
|------|------|------------|------|
| 登录页 | /login | login.html | ✅ 完成 |
| 统计看板 | /dashboard | dashboard.html | ✅ 完成 |
| 车牌管理 | /plates | plates.html | ✅ 完成 |
| 进出记录 | /records | records.html | ✅ 完成 |
| 系统设置 | /settings | settings.html | ✅ 完成 |
| 用户管理 | /users | users.html | ✅ 完成 |
| 账号设置 | /account | account.html | ✅ 完成 |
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

- 登录页：表单验证、按角色跳转（admin -> /dashboard，user -> /plates）、首次登录强制改密跳转 /account
- 统计看板：3 概览卡片 + ECharts 高峰时段折线图 + 收入柱状图，30 秒自动刷新
- 车牌管理：4 字段搜索（车牌号、业主姓名、手机号、车位号）、表头排序、到期高亮、新增/编辑弹窗、手机号校验
- 进出记录：多条件筛选、登记进场（自动补全车牌）、登记出场（自动计算费用）、导出 CSV、分页
- 系统设置：基础设置（车位总数/免费时长）、收费标准
- 用户管理：用户列表、注册用户、编辑角色、重置密码（仅管理员可见）
- 账号设置：显示用户名和角色标签、修改密码
- 角色权限：Token 和 Role 存储于 sessionStorage，路由守卫检查 requireAdmin，侧边栏菜单按角色动态生成

## 8. 变更记录
- [2026-04-05] [更新] v0.3.0 — 新增角色体系（admin/user），Token 改 sessionStorage，新增用户管理/账号设置页面，车牌管理重构（搜索/排序/到期高亮），Layout 按角色动态菜单，Login 按角色跳转
- [2026-04-02] [新增] 完成全部 5 个页面 + 登录页 + 主布局组件实现
