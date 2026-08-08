// 认证相关 API
import request from './request'

export const authApi = {
  // 注册
  register(data) {
    return request.post('/auth/register', data)
  },
  // 登录
  login(data) {
    return request.post('/auth/login', data)
  },
  // 修改密码
  changePassword(data) {
    return request.post('/auth/change-password', data)
  }
}

// 用户相关 API
export const userApi = {
  // 获取当前用户信息
  getMe() {
    return request.get('/users/me')
  },
  // 更新昵称
  updateMe(data) {
    return request.patch('/users/me', data)
  }
}
