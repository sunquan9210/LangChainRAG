// 会话相关 API
import request from './request'

export const conversationApi = {
  // 会话列表（分页）
  list(params) {
    return request.get('/conversations', { params })
  },
  // 新建会话
  create(data) {
    return request.post('/conversations', data)
  },
  // 会话历史消息（向上翻页）
  getMessages(convId, params) {
    return request.get(`/conversations/${convId}/messages`, { params })
  },
  // 重命名
  rename(convId, data) {
    return request.patch(`/conversations/${convId}`, data)
  },
  // 删除
  remove(convId) {
    return request.delete(`/conversations/${convId}`)
  }
}
