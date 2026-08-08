<template>
  <section class="chat-area">
    <!-- 空状态：还没有选择会话 -->
    <div v-if="!conversationStore.currentId" class="chat-empty">
      <div class="empty-icon">🛒</div>
      <h2>电商知识库智能问答</h2>
      <p>选择左侧会话，或新建会话开始提问</p>
      <p class="empty-tip">例如：这款手机支持快充吗？支持无线充电吗？</p>
    </div>

    <template v-else>
      <!-- 消息列表 -->
      <div ref="msgListRef" class="msg-list" @scroll="onScroll">
        <div v-if="chatStore.loadingHistory" class="msg-loading">
          <el-icon class="is-loading"><Loading /></el-icon>&nbsp;正在加载历史消息...
        </div>

        <template v-for="msg in chatStore.messages" :key="msg.id ?? msg._key">
          <!-- 用户消息 -->
          <div v-if="msg.role === 'user'" class="msg-row user-row">
            <div class="bubble user-bubble">{{ msg.content }}</div>
          </div>
          <!-- AI 消息 -->
          <div v-else class="msg-row assistant-row">
            <el-avatar :size="32" class="assistant-avatar">AI</el-avatar>
            <div class="assistant-body">
              <div class="bubble assistant-bubble">
                <!-- 流式生成中的光标 -->
                <MarkdownRenderer v-if="msg.content" :content="msg.content" :on-citation-click="handleCitationClick" />
                <span v-else-if="msg.status === 'streaming'" class="thinking">
                  <span class="dot"></span><span class="dot"></span><span class="dot"></span>
                </span>
                <span v-else class="empty-msg">（无内容）</span>
              </div>
              <!-- 引用来源区 -->
              <div v-if="msg.citations && msg.citations.length > 0" class="citations-area">
                <span class="citations-label">📎 引用来源</span>
                <div class="citation-tags">
                  <el-popover
                    v-for="(c, i) in msg.citations"
                    :key="i"
                    placement="top"
                    :width="360"
                    trigger="click"
                  >
                    <template #reference>
                      <span class="citation-tag">{{ i + 1 }}. {{ c.doc_name }}</span>
                    </template>
                    <CitationCard :citation="c" />
                  </el-popover>
                </div>
              </div>
              <div v-if="msg.status === 'failed'" class="fail-tip">⚠️ 该条回答生成失败</div>
            </div>
          </div>
        </template>

        <!-- 空会话提示 -->
        <div v-if="!chatStore.loadingHistory && chatStore.messages.length === 0" class="no-messages">
          开始你的第一轮问答吧！
        </div>
      </div>

      <!-- 输入区 -->
      <div class="input-area">
        <el-input
          v-model="inputText"
          type="textarea"
          :rows="3"
          resize="none"
          placeholder="请输入你想了解的商品问题，Enter 发送，Shift+Enter 换行"
          :disabled="chatStore.streaming"
          @keydown.enter.exact.prevent="sendMessage"
        />
        <div class="input-footer">
          <span class="input-hint">回答将引用知识库内容作为参考</span>
          <el-button type="primary" :loading="chatStore.streaming" :disabled="!inputText.trim()" @click="sendMessage">
            发送
          </el-button>
        </div>
      </div>
    </template>

    <!-- 引用详情弹窗 -->
    <el-dialog v-model="citationDialog" title="引用来源" width="480px" align-center>
      <CitationCard v-if="citationTarget" :citation="citationTarget" />
    </el-dialog>
  </section>
</template>

<script setup>
import { ref, nextTick, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'
import { useConversationStore } from '@/stores/conversation'
import { useChatStore } from '@/stores/chat'
import { streamRequest } from '@/api/sse'
import MarkdownRenderer from '@/components/MarkdownRenderer.vue'
import CitationCard from '@/components/CitationCard.vue'

const conversationStore = useConversationStore()
const chatStore = useChatStore()

const inputText = ref('')
const msgListRef = ref(null)
let msgKey = 0

// 滚动到底部
const scrollToBottom = async () => {
  await nextTick()
  if (msgListRef.value) {
    msgListRef.value.scrollTop = msgListRef.value.scrollHeight
  }
}

// 历史加载后滚动到底部
watch(
  () => chatStore.messages.length,
  () => scrollToBottom()
)

// 发送消息
const sendMessage = async () => {
  const content = inputText.value.trim()
  if (!content) return
  if (!conversationStore.currentId) {
    // 没有会话：先自动创建一个
    const conv = await conversationStore.create()
    conversationStore.select(conv.id)
  }
  if (chatStore.streaming) {
    ElMessage.warning('正在生成回答中，请稍候')
    return
  }

  inputText.value = ''
  msgKey += 1

  // 1. 立即显示用户消息（临时 id 用于渲染 key）
  chatStore.addUserMessage(content)
  const lastMsg = chatStore.messages[chatStore.messages.length - 1]
  lastMsg._key = `u-${msgKey}`

  // 2. 创建空的 AI 消息（流式填充）
  const aiMsg = chatStore.startAssistantMessage()
  aiMsg._key = `a-${msgKey}`
  await scrollToBottom()

  // 3. 通过 SSE 发送流式请求
  await streamRequest(
    '/api/messages/stream',
    {
      conversation_id: conversationStore.currentId,
      content
    },
    {
      onToken: async (delta) => {
        chatStore.appendAssistantContent(aiMsg, delta)
        // 节流滚动：内容变化时滚动到底部
        await scrollToBottom()
      },
      onCitations: (citations) => {
        aiMsg.citations = citations || []
      },
      onDone: () => {
        chatStore.finishAssistantMessage(aiMsg, aiMsg.citations)
        // 刷新会话列表（标题可能变了）
        conversationStore.load(1, conversationStore.keyword)
        scrollToBottom()
      },
      onError: (message) => {
        chatStore.failAssistantMessage(aiMsg, message)
        scrollToBottom()
      }
    }
  )
}

// 点击引用角标：弹出引用卡片（用 ElMessageBox 或弹窗展示）
const citationDialog = ref(false)
const citationTarget = ref(null)
const handleCitationClick = (num) => {
  // 找到包含该角标的 AI 消息
  const msg = chatStore.messages.find((m) => m.role === 'assistant' && m.citations && m.citations[num - 1])
  const citation = msg?.citations?.[num - 1]
  if (citation) {
    citationTarget.value = citation
    citationDialog.value = true
  }
}

// 滚动到顶部加载更早的历史（简化：M5 完善分页）
const onScroll = () => {
  if (msgListRef.value && msgListRef.value.scrollTop < 50 && chatStore.hasMore) {
    // 此处简化处理，完整向上分页在 M5 完善
  }
}
</script>

<style scoped>
.chat-area {
  flex: 1;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
}

/* 空状态 */
.chat-empty {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
}
.empty-icon {
  font-size: 64px;
}
.chat-empty h2 {
  font-size: 22px;
  color: #374151;
}
.chat-empty p {
  color: #9ca3af;
  font-size: 14px;
}
.empty-tip {
  padding: 8px 16px;
  background: #fff;
  border-radius: 20px;
  color: #6b7280 !important;
}

/* 消息列表 */
.msg-list {
  flex: 1;
  overflow-y: auto;
  padding: 20px 24px;
}
.msg-loading,
.no-messages {
  text-align: center;
  color: #9ca3af;
  font-size: 14px;
  padding: 20px;
}
.msg-row {
  display: flex;
  margin-bottom: 20px;
}
.user-row {
  justify-content: flex-end;
}
.assistant-row {
  justify-content: flex-start;
  gap: 10px;
}
.assistant-avatar {
  background: #409eff;
  flex-shrink: 0;
  margin-top: 4px;
}
.assistant-body {
  max-width: 78%;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.bubble {
  padding: 12px 16px;
  border-radius: 12px;
  font-size: 14px;
  line-height: 1.7;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
}
.user-bubble {
  max-width: 70%;
  background: #409eff;
  color: #fff;
  border-top-right-radius: 4px;
}
.assistant-bubble {
  background: #fff;
  border-top-left-radius: 4px;
  min-width: 60px;
}
.thinking {
  display: inline-flex;
  gap: 4px;
  padding: 4px 0;
}
.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #409eff;
  animation: blink 1.2s infinite;
}
.dot:nth-child(2) {
  animation-delay: 0.2s;
}
.dot:nth-child(3) {
  animation-delay: 0.4s;
}
@keyframes blink {
  0%, 80%, 100% { opacity: 0.3; }
  40% { opacity: 1; }
}
.empty-msg {
  color: #9ca3af;
}

/* 引用来源 */
.citations-area {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.citations-label {
  font-size: 12px;
  color: #9ca3af;
}
.citation-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.citation-tag {
  padding: 4px 10px;
  background: #fff;
  border: 1px solid #d9ecff;
  color: #409eff;
  border-radius: 12px;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
}
.citation-tag:hover {
  background: #ecf5ff;
}
.fail-tip {
  font-size: 12px;
  color: #f56c6c;
}

/* 输入区 */
.input-area {
  padding: 16px 24px 20px;
  border-top: 1px solid #e5e7eb;
  background: #fff;
}
.input-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 10px;
}
.input-hint {
  font-size: 12px;
  color: #9ca3af;
}
</style>
