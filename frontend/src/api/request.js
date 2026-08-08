// axios 实例：统一的请求/响应拦截
import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'

// 创建 axios 实例，所有请求走 /api 前缀（开发时由 Vite 代理到后端）
const request = axios.create({
  baseURL: '/api',
  timeout: 60000
})

// 请求拦截器：自动带上 JWT 令牌
request.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截器：统一处理错误
request.interceptors.response.use(
  (response) => {
    const res = response.data
    // 业务错误（code != 0）统一弹提示
    if (res.code !== undefined && res.code !== 0) {
      ElMessage.error(res.message || '请求失败')
      return Promise.reject(new Error(res.message))
    }
    return res
  },
  (error) => {
    const status = error.response?.status
    const msg = error.response?.data?.message
    // 401 未登录/令牌过期 → 清除登录状态跳回登录页
    if (status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      ElMessage.error(msg || '登录已失效，请重新登录')
      router.push({ path: '/login' })
    } else {
      ElMessage.error(msg || '网络错误，请稍后重试')
    }
    return Promise.reject(error)
  }
)

export default request
