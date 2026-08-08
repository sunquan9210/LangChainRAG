import { defineStore } from 'pinia'
import { conversationApi } from '@/api/conversation'

// 会话状态：管理会话列表和当前会话
export const useConversationStore = defineStore('conversation', {
  state: () => ({
    conversations: [],      // 会话列表
    total: 0,               // 总会话数
    page: 1,                // 当前页
    keyword: '',            // 搜索关键词
    currentId: null,        // 当前选中的会话 id
    loading: false          // 列表加载中
  }),

  getters: {
    currentConversation: (state) =>
      state.conversations.find((c) => c.id === state.currentId) || null
  },

  actions: {
    // 加载会话列表（刷新时重载第一页）
    async load(page = 1, keyword = '') {
      this.loading = true
      try {
        this.keyword = keyword
        const res = await conversationApi.list({ page, page_size: 20, keyword: keyword || undefined })
        if (page === 1) {
          this.conversations = res.data.list
        } else {
          this.conversations.push(...res.data.list)
        }
        this.total = res.data.total
        this.page = page
      } finally {
        this.loading = false
      }
    },

    // 新建会话
    async create(title = '新会话') {
      const res = await conversationApi.create({ title })
      this.conversations.unshift(res.data)
      this.total += 1
      return res.data
    },

    // 选择会话
    select(id) {
      this.currentId = id
    },

    // 重命名
    async rename(id, title) {
      const res = await conversationApi.rename(id, { title })
      const idx = this.conversations.findIndex((c) => c.id === id)
      if (idx !== -1) this.conversations[idx] = res.data
      return res.data
    },

    // 删除会话
    async remove(id) {
      await conversationApi.remove(id)
      this.conversations = this.conversations.filter((c) => c.id !== id)
      this.total -= 1
      if (this.currentId === id) this.currentId = null
    },

    // 从列表找会话标题
    titleOf(id) {
      return this.conversations.find((c) => c.id === id)?.title || '新会话'
    }
  }
})
