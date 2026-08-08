// 知识库相关 API
import request from './request'

export const knowledgeApi = {
  // 上传文档（multipart，可多文件）
  upload(file) {
    const formData = new FormData()
    formData.append('file', file)
    return request.post('/knowledge/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  // 文档列表（分页）
  list(params) {
    return request.get('/knowledge/documents', { params })
  },
  // 文档详情
  detail(id) {
    return request.get(`/knowledge/documents/${id}`)
  },
  // 文档切片列表
  chunks(id, params) {
    return request.get(`/knowledge/documents/${id}/chunks`, { params })
  },
  // 删除文档
  remove(id) {
    return request.delete(`/knowledge/documents/${id}`)
  },
  // 知识库统计
  stats() {
    return request.get('/knowledge/stats')
  }
}
