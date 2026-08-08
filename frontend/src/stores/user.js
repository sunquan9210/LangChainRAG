import { defineStore } from 'pinia'

// 用户状态：管理 token 和用户信息（登录/退出登录）
export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    user: JSON.parse(localStorage.getItem('user') || 'null')
  }),

  getters: {
    isLoggedIn: (state) => !!state.token,
    isAdmin: (state) => state.user?.role === 'admin',
    nickname: (state) => state.user?.nickname || state.user?.username || ''
  },

  actions: {
    // 登录成功后保存令牌和用户信息
    setLogin(token, user) {
      this.token = token
      this.user = user
      localStorage.setItem('token', token)
      localStorage.setItem('user', JSON.stringify(user))
    },
    // 更新用户信息（如改昵称后）
    setUser(user) {
      this.user = user
      localStorage.setItem('user', JSON.stringify(user))
    },
    // 退出登录
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    }
  }
})
