// SSE 流式请求助手
// 说明：EventSource 只支持 GET，而我们的问答接口是 POST（带消息体），
// 所以用 fetch + ReadableStream 手动解析 SSE 帧。

// 解析 SSE 帧：返回事件列表 [{type, data}]
// 导出此纯函数便于单元测试
export function parseSSEChunk(buffer) {
  const events = []
  // SSE 帧以空行分隔
  const frames = buffer.split('\n\n')
  // 保留最后一个不完整的帧（可能被截断）
  const lastFrame = frames.pop()

  for (const frame of frames) {
    const lines = frame.split('\n')
    let eventType = 'message'
    let dataStr = ''
    for (const line of lines) {
      if (line.startsWith('event:')) {
        eventType = line.slice(6).trim()
      } else if (line.startsWith('data:')) {
        dataStr += line.slice(5).trim()
      }
    }
    if (dataStr) {
      try {
        const parsed = JSON.parse(dataStr)
        // 关键：我们的 SSE 把 type 放在 data JSON 里（如 {"type":"token","content":"支"}），
        // 所以事件类型要从 data 里取，而不是用 SSE 的 event: 行
        events.push({ type: parsed.type || eventType, data: parsed })
      } catch (e) {
        events.push({ type: eventType, data: dataStr })
      }
    }
  }
  return { events, rest: lastFrame }
}

/**
 * 发送流式问答请求并处理事件。
 * @param {string} url 请求地址（如 /api/messages/stream）
 * @param {object} body 请求体
 * @param {object} handlers 事件处理器 { onToken, onCitations, onDone, onError }
 */
export async function streamRequest(url, body, handlers) {
  const token = localStorage.getItem('token')

  const response = await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`
    },
    body: JSON.stringify(body)
  })

  if (!response.ok) {
    // 非流式错误响应
    let message = `请求失败 (${response.status})`
    try {
      const err = await response.json()
      message = err.message || message
    } catch (e) { /* 忽略 */ }
    handlers.onError?.(message)
    return
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })

      const { events, rest } = parseSSEChunk(buffer)
      buffer = rest

      for (const event of events) {
        if (event.type === 'token') {
          handlers.onToken?.(event.data.content || '')
        } else if (event.type === 'citations') {
          handlers.onCitations?.(event.data.citations || event.data || [])
        } else if (event.type === 'done') {
          handlers.onDone?.(event.data)
        } else if (event.type === 'error') {
          handlers.onError?.(event.data?.message || '生成失败')
        }
      }
    }
  } catch (e) {
    handlers.onError?.('网络连接中断，请重试')
  }
}
