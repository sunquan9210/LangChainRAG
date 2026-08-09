<template>
  <div class="auth-page">
    <!-- 左侧品牌区（仅宽屏显示） -->
    <aside class="auth-brand">
      <div class="brand-inner">
        <div class="brand-logo">
          <span class="brand-mark">🛒</span>
          <span class="brand-name">知识库问答</span>
        </div>
        <h1 class="brand-title">让每个商品问题<br />都有据可答</h1>
        <p class="brand-desc">
          基于 LangChain 的 RAG 智能问答，回答自动引用知识库片段，可查证、可信赖。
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
          <h2>欢迎回来</h2>
          <p>登录以继续你的商品问答</p>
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
              登录
            </el-button>
          </el-form-item>
        </el-form>

        <div class="auth-footer">
          <span>还没有账号？</span>
          <router-link to="/register" class="auth-link">立即注册</router-link>
        </div>
      </div>
    </main>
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
  background: var(--color-paper-0);
}

/* ===== 左侧品牌区 ===== */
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

/* ===== 右侧表单区 ===== */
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

/* ===== 响应式：窄屏隐藏品牌区 ===== */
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
