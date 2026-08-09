<template>
  <div class="chat-layout">
    <!-- 顶部导航 -->
    <header class="chat-header">
      <div class="header-left">
        <span class="logo">🛒</span>
        <span class="app-name">知识库问答</span>
      </div>
      <div class="header-right">
        <el-button v-if="userStore.isAdmin" link type="primary" class="admin-link" @click="$router.push('/admin')">
          <el-icon><Setting /></el-icon>
          <span>知识库管理</span>
        </el-button>
        <el-dropdown trigger="click" @command="handleCommand">
          <span class="user-trigger">
            <el-avatar :size="30" class="user-avatar">{{ userStore.nickname.slice(0, 1) }}</el-avatar>
            <span class="user-name">{{ userStore.nickname }}</span>
            <el-icon class="user-caret"><ArrowDown /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="password">修改密码</el-dropdown-item>
              <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </header>

    <!-- 主体 -->
    <main class="chat-main">
      <router-view />
    </main>

    <!-- 修改密码弹窗 -->
    <el-dialog v-model="pwdVisible" title="修改密码" width="420px" destroy-on-close>
      <el-form ref="pwdFormRef" :model="pwdForm" :rules="pwdRules" label-width="90px">
        <el-form-item label="原密码" prop="old_password">
          <el-input v-model="pwdForm.old_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="新密码" prop="new_password">
          <el-input v-model="pwdForm.new_password" type="password" show-password />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="pwdVisible = false">取消</el-button>
        <el-button type="primary" :loading="pwdLoading" @click="submitPassword">确认修改</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowDown, Setting } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { authApi } from '@/api/auth'

const router = useRouter()
const userStore = useUserStore()

const pwdVisible = ref(false)
const pwdLoading = ref(false)
const pwdFormRef = ref(null)
const pwdForm = reactive({ old_password: '', new_password: '' })
const pwdRules = {
  old_password: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '新密码至少 6 位', trigger: 'blur' }
  ]
}

const handleCommand = async (command) => {
  if (command === 'password') {
    pwdForm.old_password = ''
    pwdForm.new_password = ''
    pwdVisible.value = true
  } else if (command === 'logout') {
    userStore.logout()
    router.push('/login')
    ElMessage.success('已退出登录')
  }
}

const submitPassword = async () => {
  await pwdFormRef.value.validate()
  pwdLoading.value = true
  try {
    await authApi.changePassword(pwdForm)
    ElMessage.success('密码修改成功，请重新登录')
    pwdVisible.value = false
    userStore.logout()
    router.push('/login')
  } finally {
    pwdLoading.value = false
  }
}
</script>

<style scoped>
.chat-layout {
  display: flex;
  flex-direction: column;
  height: 100%;
}
.chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 56px;
  padding: 0 var(--space-6);
  background: oklch(99% 0.004 250 / 0.85);
  backdrop-filter: blur(12px);
  border-bottom: var(--rule-hair);
  position: relative;
  z-index: 10;
}
.header-left {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}
.logo {
  font-size: 22px;
}
.app-name {
  font-size: var(--text-lg);
  font-weight: 700;
  letter-spacing: -0.01em;
  color: var(--color-ink-1);
}
.header-right {
  display: flex;
  align-items: center;
  gap: var(--space-6);
}
.admin-link {
  display: flex;
  align-items: center;
  gap: 4px;
  font-weight: 500;
}
.user-trigger {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  cursor: pointer;
  padding: 4px 8px;
  border-radius: var(--radius-full);
  transition: background var(--dur-fast) var(--ease-out);
  outline: none;
}
.user-trigger:hover {
  background: var(--color-paper-2);
}
.user-avatar {
  background: var(--color-accent);
  font-weight: 600;
}
.user-name {
  font-size: var(--text-sm);
  color: var(--color-ink-1);
  font-weight: 500;
}
.user-caret {
  color: var(--color-ink-3);
  font-size: 12px;
}
.chat-main {
  flex: 1;
  min-height: 0;
  overflow: hidden;
}
</style>
