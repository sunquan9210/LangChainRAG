<template>
  <div class="admin-layout">
    <el-container class="admin-container">
      <!-- 侧边菜单 -->
      <el-aside width="220px" class="admin-aside">
        <div class="admin-logo">
          <span class="logo-mark">🛒</span>
          <span>知识库管理</span>
        </div>
        <el-menu
          :default-active="route.path"
          router
          class="admin-menu"
          background-color="transparent"
          text-color="var(--color-ink-2)"
          active-text-color="var(--color-accent)"
        >
          <el-menu-item index="/admin">
            <el-icon><Folder /></el-icon>
            <span>知识库管理</span>
          </el-menu-item>
        </el-menu>
        <div class="aside-footer">
          <el-button link @click="$router.push('/')">← 返回问答</el-button>
        </div>
      </el-aside>

      <el-container>
        <!-- 顶部栏 -->
        <el-header class="admin-header">
          <span class="header-title">管理员后台</span>
          <div class="admin-header-right">
            <el-button size="small" @click="$router.push('/')">返回问答</el-button>
            <el-button size="small" type="danger" plain @click="logout">退出登录</el-button>
          </div>
        </el-header>
        <!-- 内容区 -->
        <el-main class="admin-main">
          <router-view />
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script setup>
import { useRoute, useRouter } from 'vue-router'
import { Folder } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const logout = () => {
  userStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.admin-layout {
  height: 100%;
}
.admin-container {
  height: 100%;
}
.admin-aside {
  background: var(--color-paper-1);
  border-right: var(--rule-hair);
  height: 100%;
  display: flex;
  flex-direction: column;
}
.admin-logo {
  height: 56px;
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: 0 var(--space-6);
  font-weight: 700;
  font-size: var(--text-base);
  color: var(--color-ink-1);
  border-bottom: var(--rule-hair);
}
.logo-mark {
  font-size: 20px;
}
.admin-menu {
  border-right: none;
  background: transparent;
}
.aside-footer {
  margin-top: auto;
  padding: var(--space-4);
  border-top: var(--rule-hair);
}
.admin-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: oklch(99% 0.004 250 / 0.85);
  backdrop-filter: blur(12px);
  border-bottom: var(--rule-hair);
}
.header-title {
  font-weight: 600;
  color: var(--color-ink-1);
}
.admin-main {
  background: var(--color-paper-0);
}
</style>
