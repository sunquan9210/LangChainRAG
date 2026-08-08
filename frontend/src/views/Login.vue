<template>
  <div class="auth-page">
    <div class="auth-card">
      <div class="auth-title">
        <span class="auth-logo">🛒</span>
        <h2>电商知识库问答系统</h2>
        <p>基于 LangChain 的智能商品问答助手</p>
      </div>

      <el-form ref="formRef" :model="form" :rules="rules" size="large" @keyup.enter="submit">
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="用户名" :prefix-icon="User" />
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="form.password" type="password" placeholder="密码" :prefix-icon="Lock" show-password />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" class="submit-btn" :loading="loading" @click="submit">
            登 录
          </el-button>
        </el-form-item>
      </el-form>

      <div class="auth-footer">
        <span>还没有账号？</span>
        <router-link to="/register">立即注册</router-link>
      </div>

      <div class="admin-tip">管理员账号：admin ｜ 密码：123456</div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { authApi } from '@/api/auth'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const formRef = ref(null)
const loading = ref(false)
const form = reactive({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

const submit = async () => {
  await formRef.value.validate()
  loading.value = true
  try {
    const res = await authApi.login(form)
    userStore.setLogin(res.data.access_token, res.data.user)
    ElMessage.success('登录成功')
    // 登录后跳回来源页（或按角色分流）
    const redirect = route.query.redirect
    if (redirect) router.push(redirect)
    else router.push(userStore.isAdmin ? '/admin' : '/')
  } catch (e) {
    // 错误已由拦截器提示
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-page {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #409eff 0%, #1f6feb 50%, #0f3d91 100%);
}
.auth-card {
  width: 400px;
  padding: 40px 36px;
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.18);
}
.auth-title {
  text-align: center;
  margin-bottom: 28px;
}
.auth-logo {
  font-size: 40px;
}
.auth-title h2 {
  margin-top: 12px;
  font-size: 20px;
  color: #1f2937;
}
.auth-title p {
  margin-top: 6px;
  font-size: 13px;
  color: #9ca3af;
}
.submit-btn {
  width: 100%;
}
.auth-footer {
  margin-top: 16px;
  text-align: center;
  font-size: 14px;
  color: #6b7280;
}
.auth-footer a {
  color: #409eff;
  text-decoration: none;
  font-weight: 600;
}
.admin-tip {
  margin-top: 20px;
  padding: 10px;
  text-align: center;
  font-size: 12px;
  color: #9ca3af;
  background: #f5f7fa;
  border-radius: 8px;
}
</style>
