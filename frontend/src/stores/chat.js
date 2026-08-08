import { defineStore } from 'pinia'
import { conversationApi } from '@/api/conversation'

// 聊天状态：管理当前会话的消息数组、流式接收、引用展示
export const useChatStore = defineStore('chat', {
  state: () => ({
    messages: [],       // 当前会话的消息 [{id, role, content, citations, status}]
    streaming: false,   // 是否正在流式接收 AI 回答
    loadingHistory: false,
    hasMore: true
  }),

  getters: {
    // 最后一条 AI 消息（流式更新时用它）
    lastAssistantMsg: (state) => state.messages[state.messages.length - 1]
  },

  actions: {
    // 清空（切换会话时调用）
    reset() {
      this.messages = []
      this.streaming = false
      this.hasMore = true
    },

    // 加载会话历史（初次加载第一页）
    async loadHistory(convId) {
      this.reset()
      this.loadingHistory = true
      try {
        const res = await conversationApi.getMessages(convId, { page_size: 50 })
        this.messages = (res.data.list || []).map((m) => ({
          id: m.id,
          role: m.role,
          content: m.content,
          citations: m.citation_json || [],
          status: m.status
        }))
        this.hasMore = res.data.total > 0 || this.messages.length > 0
      } finally {
        this.loadingHistory = false
      }
    },

    // 追加一条消息（用户提问）
    addUserMessage(content) {
      this.messages.push({ id: null, role: 'user', content, citations: [], status: 'complete' })
    },

    // 追加一条空的 AI 消息（流式填充）
    startAssistantMessage() {
      const msg = { id: null, role: 'assistant', content: '', citations: [], status: 'streaming' }
      this.messages.push(msg)
      this.streaming = true
      return msg
    },

    // 追加 AI 流式内容片段
    appendAssistantContent(msg, delta) {
      msg.content += delta
    },

    // AI 回答完成：设置引用和状态
    finishAssistantMessage(msg, citations) {
      msg.citations = citations || []
      msg.status = 'complete'
      this.streaming = false
    },

    // AI 回答失败
    failAssistantMessage(msg, errorMsg) {
      msg.content = errorMsg || '回答生成失败，请重试'
      msg.status = 'failed'
      this.streaming = false
    }
  }
})
