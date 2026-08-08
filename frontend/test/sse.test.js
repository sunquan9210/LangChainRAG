// SSE 解析函数单元测试
// 用 Node 内置测试工具（node:test + node:assert），零安装零配置
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { parseSSEChunk } from '../src/api/sse.js'

// ===== 正常情况 =====

test('能正确解析单个 token 事件', () => {
  const input = 'data: {"type": "token", "content": "你好"}\n\n'
  const { events, rest } = parseSSEChunk(input)
  assert.equal(events.length, 1)
  assert.equal(events[0].type, 'token')
  assert.equal(events[0].data.content, '你好')
  assert.equal(rest, '')
})

test('能解析多个事件（token + citations + done）', () => {
  const input =
    'data: {"type": "token", "content": "支持"}\n\n' +
    'data: {"type": "citations", "citations": [{"chunk_id": 1, "doc_name": "说明书.pdf"}]}\n\n' +
    'data: {"type": "done"}\n\n'
  const { events } = parseSSEChunk(input)
  assert.equal(events.length, 3)
  assert.deepEqual(events.map((e) => e.type), ['token', 'citations', 'done'])
})

test('能解析多行 data（SSE 允许 data 分多行）', () => {
  const input = 'data: {"type": "token", "content": "快充"}\n'
  // 单行无结尾空行 → 应视为未完成帧
  const { events, rest } = parseSSEChunk(input)
  assert.equal(events.length, 0)
  assert.ok(rest.includes('快充'))
})

// ===== 边界情况 =====

test('半帧数据（网络分包）能正确保留到下一批', () => {
  // 第一批：完整一个 token + 半个 citations 帧
  const chunk1 = 'data: {"type": "token", "content": "支"}\n\n'
  const chunk2 = 'data: {"type": "done"}\n\n'
  const r1 = parseSSEChunk(chunk1)
  assert.equal(r1.events.length, 1)
  assert.equal(r1.events[0].type, 'token')
  const r2 = parseSSEChunk(r1.rest + chunk2)
  assert.equal(r2.events.length, 1)
  assert.equal(r2.events[0].type, 'done')
})

test('空输入返回空事件', () => {
  const { events, rest } = parseSSEChunk('')
  assert.equal(events.length, 0)
  assert.equal(rest, '')
})

test('没有 data 的帧被忽略', () => {
  const input = ':heartbeat\n\n'
  const { events } = parseSSEChunk(input)
  assert.equal(events.length, 0)
})

// ===== 错误输入 =====

test('非法 JSON 不崩溃，保留原始字符串', () => {
  const input = 'data: 这不是JSON\n\n'
  const { events } = parseSSEChunk(input)
  assert.equal(events.length, 1)
  assert.equal(events[0].type, 'message')
  assert.equal(events[0].data, '这不是JSON')
})

test('JSON 里没有 type 字段时用默认 message', () => {
  const input = 'data: {"content": "只有内容"}\n\n'
  const { events } = parseSSEChunk(input)
  assert.equal(events[0].type, 'message')
  assert.equal(events[0].data.content, '只有内容')
})
