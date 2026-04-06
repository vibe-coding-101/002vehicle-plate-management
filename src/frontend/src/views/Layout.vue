<template>
  <div class="layout">
    <!-- 移动端遮罩 -->
    <div
      v-if="sidebarVisible"
      class="sidebar-overlay"
      @click="sidebarVisible = false"
    />

    <!-- 侧边栏 -->
    <aside class="sidebar" :class="{ open: sidebarVisible }">
      <div class="sidebar-logo">
        <div class="logo-icon">
          <el-icon :size="20" color="#fff"><Van /></el-icon>
        </div>
        <span>车牌管理系统</span>
      </div>

      <nav class="sidebar-nav">
        <router-link
          v-for="item in navItems"
          :key="item.path"
          :to="item.path"
          class="nav-item"
          :class="{ active: currentPath === item.path }"
          @click="sidebarVisible = false"
        >
          <el-icon :size="20"><component :is="item.icon" /></el-icon>
          {{ item.label }}
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <div class="user-info">
          <div class="avatar">{{ username.charAt(0) }}</div>
          <div>
            <div class="user-name">{{ username }}</div>
            <a class="logout" @click.prevent="handleLogout">退出登录</a>
          </div>
        </div>
      </div>
    </aside>

    <!-- 主内容区 -->
    <div class="main">
      <header class="topbar">
        <div class="topbar-left">
          <button class="menu-btn" @click="sidebarVisible = !sidebarVisible">
            <el-icon :size="22"><Expand /></el-icon>
          </button>
          <h1>{{ pageTitle }}</h1>
        </div>
        <div class="topbar-right">
          <el-tag :type="isAdmin ? '' : 'info'" size="small" effect="plain">
            {{ isAdmin ? '管理员' : '普通用户' }}
          </el-tag>
          <span class="user-badge">{{ username }}</span>
        </div>
      </header>

      <div class="content">
        <router-view />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { Van, Expand, DataBoard, Tickets, Document, Setting, User, Key } from '@element-plus/icons-vue'
import { useAuth } from '../composables/useAuth'

const route = useRoute()
const { user, fetchUser, logout, isAdmin } = useAuth()

const sidebarVisible = ref(false)

const username = computed(() => user.value?.username || '')
const currentPath = computed(() => route.path)
const pageTitle = computed(() => route.meta?.title || '')

const navItems = computed(() => {
  if (isAdmin.value) {
    return [
      { path: '/dashboard', label: '统计看板', icon: DataBoard },
      { path: '/plates', label: '车牌管理', icon: Tickets },
      { path: '/records', label: '进出记录', icon: Document },
      { path: '/users', label: '用户管理', icon: User },
      { path: '/settings', label: '系统设置', icon: Setting },
      { path: '/account', label: '账号设置', icon: Key }
    ]
  }
  return [
    { path: '/plates', label: '车牌管理', icon: Tickets },
    { path: '/records', label: '进出记录', icon: Document },
    { path: '/account', label: '账号设置', icon: Key }
  ]
})

function handleLogout() {
  logout()
}

onMounted(() => {
  fetchUser()
})
</script>

<style scoped>
.layout {
  display: flex;
  min-height: 100vh;
  background: #F1F5F9;
}

.sidebar-overlay {
  display: none;
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  z-index: 99;
}

.sidebar {
  width: 220px;
  background: #0F172A;
  color: #fff;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  position: fixed;
  top: 0;
  left: 0;
  bottom: 0;
  z-index: 100;
  transition: transform 0.3s;
}

.sidebar-logo {
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 12px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.logo-icon {
  width: 36px;
  height: 36px;
  background: #2563EB;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.sidebar-logo span {
  font-size: 15px;
  font-weight: 600;
  white-space: nowrap;
}

.sidebar-nav {
  padding: 12px 0;
  flex: 1;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 20px;
  color: #94A3B8;
  text-decoration: none;
  font-size: 14px;
  transition: all 0.15s;
  border-left: 3px solid transparent;
  cursor: pointer;
}

.nav-item:hover {
  color: #E2E8F0;
  background: rgba(255, 255, 255, 0.05);
}

.nav-item.active {
  color: #fff;
  background: rgba(37, 99, 235, 0.15);
  border-left-color: #2563EB;
  font-weight: 500;
}

.sidebar-footer {
  padding: 16px 20px;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
}

.user-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.avatar {
  width: 32px;
  height: 32px;
  background: #2563EB;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  font-weight: 600;
  flex-shrink: 0;
}

.user-name {
  font-size: 13px;
  color: #E2E8F0;
}

.logout {
  font-size: 12px;
  color: #64748B;
  cursor: pointer;
  text-decoration: none;
}

.logout:hover {
  color: #EF4444;
}

.main {
  flex: 1;
  margin-left: 220px;
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.topbar {
  background: #fff;
  padding: 0 24px;
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #E2E8F0;
  position: sticky;
  top: 0;
  z-index: 50;
}

.topbar-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.topbar h1 {
  font-size: 17px;
  font-weight: 600;
  color: #0F172A;
}

.topbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.user-badge {
  font-size: 13px;
  color: #64748B;
}

.menu-btn {
  display: none;
  width: 36px;
  height: 36px;
  border: none;
  background: none;
  cursor: pointer;
  border-radius: 6px;
  align-items: center;
  justify-content: center;
}

.menu-btn:hover {
  background: #F1F5F9;
}

.content {
  padding: 24px;
  flex: 1;
}

@media (max-width: 767px) {
  .sidebar {
    transform: translateX(-100%);
  }

  .sidebar.open {
    transform: translateX(0);
  }

  .sidebar-overlay {
    display: block;
  }

  .main {
    margin-left: 0;
  }

  .menu-btn {
    display: flex;
  }

  .content {
    padding: 16px;
  }
}
</style>
