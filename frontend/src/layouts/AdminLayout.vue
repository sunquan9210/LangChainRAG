<template>
  <div class="admin-layout">
    <el-container class="admin-container">
      <!-- 侧边菜单 -->
      <el-aside width="220px" class="admin-aside">
        <div class="admin-logo">🛒 知识库管理</div>
        <el-menu
          :default-active="route.path"
          router
          class="admin-menu"
          background-color="#1f2937"
          text-color="#d1d5db"
          active-text-color="#ffffff"
        >
          <el-menu-item index="/admin">
            <el-icon><Folder /></el-icon>
            <span>知识库管理</span>
          </el-menu-item>
        </el-menu>
      </el-aside>

      <el-container>
        <!-- 顶部栏 -->
        <el-header class="admin-header">
          <span>管理员后台</span>
          <div class="admin-header-right">
            <el-button size="small" @click="$router.push('/')">← 返回问答</el-button>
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
  background: #1f2937;
  height: 100%;
}
.admin-logo {
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-weight: 700;
  font-size: 16px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}
.admin-menu {
  border-right: none;
}
.admin-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #fff;
  border-bottom: 1px solid #e5e7eb;
  font-weight: 600;
  color: #374151;
}
.admin-main {
  background: #f5f7fa;
}
</style>
