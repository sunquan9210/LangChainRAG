<template>
  <div class="auth-page">
    <!-- 左侧品牌区 -->
    <aside class="auth-brand">
      <div class="brand-inner">
        <div class="brand-logo">
          <span class="brand-mark">🛒</span>
          <span class="brand-name">知识库问答</span>
        </div>
        <h1 class="brand-title">创建账号<br />开始智能问答</h1>
        <p class="brand-desc">
          注册后即可向商品知识库提问，回答自动标注引用来源，方便查证。
        </p>
        <div class="brand-feats">
          <span class="feat-chip">RAG 检索增强</span>
          <span class="feat-chip">引用溯源</span>
          <span class="feat-chip">多会话历史</span>
        </div>
      </div>
    </aside>

    <!-- 右侧表单区 -->
    <main class="auth-form-wrap">
      <div class="auth-card">
        <div class="auth-title">
          <h2>创建账号</h2>
          <p>几秒钟即可完成注册</p>
        </div>

        <el-form ref="formRef" :model="form" :rules="rules" size="large" @keyup.enter="submit">
          <el-form-item prop="username">
            <el-input v-model="form.username" placeholder="用户名（3-50字符）" :prefix-icon="User" />
          </el-form-item>
          <el-form-item prop="nickname">
            <el-input v-model="form.nickname" placeholder="昵称（可选）" :prefix-icon="Postcard" />
          </el-form-item>
          <el-form-item prop="password">
            <el-input v-model="form.password" type="password" placeholder="密码（至少6位）" :prefix-icon="Lock" show-password />
          </el-form-item>
          <el-form-item prop="confirmPassword">
            <el-input v-model="form.confirmPassword" type="password" placeholder="确认密码" :prefix-icon="Lock" show-password />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" class="submit-btn" :loading="loading" @click="submit">
              注册
            </el-button>
          </el-form-item>
        </el-form>

        <div class="auth-footer">
          <span>已有账号？</span>
          <router-link to="/login" class="auth-link">去登录</router-link>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock, Postcard } from '@element-plus/icons-vue'
import { authApi } from '@/api/auth'

const router = useRouter()
const formRef = ref(null)
const loading = ref(false)
const form = reactive({ username: '', nickname: '', password: '', confirmPassword: '' })

const validateConfirm = (rule, value, callback) => {
  if (value !== form.password) callback(new Error('两次输入的密码不一致'))
  else callback()
}

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 50, message: '用户名长度 3-50 字符', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码至少 6 位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请再次输入密码', trigger: 'blur' },
    { validator: validateConfirm, trigger: 'blur' }
  ]
}

const submit = async () => {
  await formRef.value.validate()
  loading.value = true
  try {
    await authApi.register({
      username: form.username,
      password: form.password,
      nickname: form.nickname || undefined
    })
    ElMessage.success('注册成功，请登录')
    router.push('/login')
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
  background: var(--color-paper-0);
}

.auth-brand {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--space-12);
  background:
    radial-gradient(ellipse at 20% 20%, oklch(92% 0.05 260 / 0.4), transparent 50%),
    radial-gradient(ellipse at 80% 80%, oklch(95% 0.04 255 / 0.5), transparent 50%),
    var(--color-paper-1);
  border-right: var(--rule-hair);
}
.brand-inner {
  max-width: 420px;
}
.brand-logo {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  margin-bottom: var(--space-12);
}
.brand-mark {
  font-size: 28px;
}
.brand-name {
  font-size: var(--text-lg);
  font-weight: 700;
  color: var(--color-ink-1);
  letter-spacing: -0.01em;
}
.brand-title {
  font-family: var(--font-display);
  font-size: var(--text-display);
  font-weight: 700;
  line-height: 1.15;
  letter-spacing: -0.02em;
  color: var(--color-ink-1);
  margin-bottom: var(--space-6);
}
.brand-desc {
  font-size: var(--text-base);
  line-height: 1.7;
  color: var(--color-ink-2);
  margin-bottom: var(--space-8);
}
.brand-feats {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}
.feat-chip {
  padding: var(--space-1) var(--space-3);
  font-size: var(--text-xs);
  font-weight: 500;
  color: var(--color-accent);
  background: var(--color-accent-soft);
  border-radius: var(--radius-full);
}

.auth-form-wrap {
  width: 440px;
  min-width: 440px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--space-8);
  background: var(--color-paper-0);
}
.auth-card {
  width: 100%;
  max-width: 360px;
}
.auth-title {
  margin-bottom: var(--space-8);
}
.auth-title h2 {
  font-family: var(--font-display);
  font-size: var(--text-2xl);
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--color-ink-1);
  margin-bottom: var(--space-2);
}
.auth-title p {
  font-size: var(--text-sm);
  color: var(--color-ink-3);
}
.submit-btn {
  width: 100%;
  height: 44px;
  font-weight: 600;
}
.auth-footer {
  margin-top: var(--space-6);
  text-align: center;
  font-size: var(--text-sm);
  color: var(--color-ink-3);
}
.auth-link {
  color: var(--color-accent);
  text-decoration: none;
  font-weight: 600;
  margin-left: var(--space-1);
}
.auth-link:hover {
  text-decoration: underline;
}

@media (max-width: 768px) {
  .auth-brand {
    display: none;
  }
  .auth-form-wrap {
    width: 100%;
    min-width: 0;
  }
}
</style>
