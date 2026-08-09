<template>
  <section class="chat-area">
    <!-- 空状态：还没有选择会话 -->
    <div v-if="!conversationStore.currentId" class="chat-empty">
      <div class="empty-icon">🛒</div>
      <h2>电商知识库智能问答</h2>
      <p>选择左侧会话，或新建会话开始提问</p>
      <div class="empty-tips">
        <span class="tip-chip">这款手机支持快充吗？</span>
        <span class="tip-chip">电池续航怎么样？</span>
        <span class="tip-chip">手机防水吗？</span>
      </div>
    </div>

    <template v-else>
      <!-- 消息列表 -->
      <div ref="msgListRef" class="msg-list">
        <div v-if="chatStore.loadingHistory" class="msg-loading">
          <el-icon class="is-loading"><Loading /></el-icon>
          <span>正在加载历史消息…</span>
        </div>

        <template v-for="msg in chatStore.messages" :key="msg.id ?? msg._key">
          <!-- 用户消息 -->
          <div v-if="msg.role === 'user'" class="msg-row user-row">
            <div class="bubble user-bubble">{{ msg.content }}</div>
          </div>
          <!-- AI 消息 -->
          <div v-else class="msg-row assistant-row">
            <el-avatar :size="30" class="assistant-avatar">AI</el-avatar>
            <div class="assistant-body">
              <div class="bubble assistant-bubble">
                <MarkdownRenderer v-if="msg.content" :content="msg.content" :on-citation-click="handleCitationClick" />
                <span v-else-if="msg.status === 'streaming'" class="thinking">
                  <span class="dot"></span><span class="dot"></span><span class="dot"></span>
                </span>
                <span v-else class="empty-msg">（无内容）</span>
              </div>
              <div v-if="msg.citations && msg.citations.length > 0" class="citations-area">
                <span class="citations-label">引用来源</span>
                <div class="citation-tags">
                  <el-popover
                    v-for="(c, i) in msg.citations"
                    :key="i"
                    placement="top"
                    :width="360"
                    trigger="click"
                  >
                    <template #reference>
                      <span class="citation-tag"><span class="tag-num">{{ i + 1 }}</span>{{ c.doc_name }}</span>
                    </template>
                    <CitationCard :citation="c" />
                  </el-popover>
                </div>
              </div>
              <div v-if="msg.status === 'failed'" class="fail-tip">⚠️ 该条回答生成失败</div>
            </div>
          </div>
        </template>

        <div v-if="!chatStore.loadingHistory && chatStore.messages.length === 0" class="no-messages">
          开始你的第一轮问答吧
        </div>
      </div>

      <!-- 输入区 -->
      <div class="input-area">
        <div class="input-box">
          <el-input
            v-model="inputText"
            type="textarea"
            :rows="2"
            resize="none"
            placeholder="请输入你想了解的商品问题，Enter 发送，Shift+Enter 换行"
            :disabled="chatStore.streaming"
            @keydown.enter.exact.prevent="sendMessage"
          />
          <div class="input-footer">
            <span class="input-hint">回答将引用知识库内容作为参考</span>
            <el-button type="primary" class="send-btn" :loading="chatStore.streaming" :disabled="!inputText.trim()" @click="sendMessage">
              <span v-if="!chatStore.streaming">发送</span>
            </el-button>
          </div>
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

// 点击引用角标：弹出引用卡片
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
</script>

<style scoped>
.chat-area {
  flex: 1;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--color-paper-0);
}

/* ===== 空状态 ===== */
.chat-empty {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--space-4);
  padding: var(--space-8);
}
.empty-icon {
  font-size: 56px;
  opacity: 0.9;
}
.chat-empty h2 {
  font-family: var(--font-display);
  font-size: var(--text-2xl);
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--color-ink-1);
}
.chat-empty p {
  color: var(--color-ink-3);
  font-size: var(--text-sm);
}
.empty-tips {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: var(--space-2);
  margin-top: var(--space-4);
}
.tip-chip {
  padding: var(--space-2) var(--space-4);
  font-size: var(--text-sm);
  color: var(--color-ink-2);
  background: var(--color-paper-1);
  border: var(--rule-hair);
  border-radius: var(--radius-full);
  cursor: default;
  transition: all var(--dur-fast) var(--ease-out);
}
.tip-chip:hover {
  color: var(--color-accent);
  border-color: var(--color-accent);
  background: var(--color-accent-soft);
}

/* ===== 消息列表 ===== */
.msg-list {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-6) var(--space-8);
  scroll-behavior: smooth;
}
.msg-loading,
.no-messages {
  text-align: center;
  color: var(--color-ink-3);
  font-size: var(--text-sm);
  padding: var(--space-6);
}
.msg-row {
  display: flex;
  margin-bottom: var(--space-6);
  animation: msg-in var(--dur-normal) var(--ease-out);
}
@keyframes msg-in {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}
.user-row {
  justify-content: flex-end;
}
.assistant-row {
  justify-content: flex-start;
  gap: var(--space-3);
}
.assistant-avatar {
  background: var(--color-accent);
  flex-shrink: 0;
  margin-top: 2px;
  font-weight: 600;
  font-size: var(--text-xs);
}
.assistant-body {
  max-width: 76%;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}
.bubble {
  padding: var(--space-4) var(--space-5);
  border-radius: var(--radius-lg);
  font-size: var(--text-sm);
  line-height: 1.75;
  box-shadow: var(--shadow-sm);
}
.user-bubble {
  max-width: 70%;
  background: var(--color-accent);
  color: var(--color-accent-ink);
  border-top-right-radius: 4px;
}
.assistant-bubble {
  background: var(--color-paper-1);
  border: var(--rule-hair);
  border-top-left-radius: 4px;
  min-width: 80px;
}
.thinking {
  display: inline-flex;
  gap: 4px;
  padding: 4px 0;
}
.dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--color-accent);
  animation: blink 1.2s infinite;
}
.dot:nth-child(2) { animation-delay: 0.2s; }
.dot:nth-child(3) { animation-delay: 0.4s; }
@keyframes blink {
  0%, 80%, 100% { opacity: 0.25; }
  40% { opacity: 1; }
}
.empty-msg {
  color: var(--color-ink-3);
}

/* ===== 引用来源 ===== */
.citations-area {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding-left: var(--space-2);
}
.citations-label {
  font-size: var(--text-xs);
  font-weight: 600;
  color: var(--color-ink-3);
  letter-spacing: 0.02em;
}
.citation-tags {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}
.citation-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 12px 3px 4px;
  background: var(--color-paper-0);
  border: var(--rule-hair);
  color: var(--color-ink-2);
  border-radius: var(--radius-full);
  font-size: var(--text-xs);
  cursor: pointer;
  transition: all var(--dur-fast) var(--ease-out);
}
.citation-tag:hover {
  color: var(--color-accent);
  border-color: var(--color-accent);
  background: var(--color-accent-soft);
}
.tag-num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 18px;
  height: 18px;
  padding: 0 4px;
  font-size: 11px;
  font-weight: 600;
  font-family: var(--font-mono);
  color: var(--color-accent);
  background: var(--color-accent-soft);
  border-radius: var(--radius-full);
}
.fail-tip {
  font-size: var(--text-xs);
  color: var(--color-danger);
}

/* ===== 输入区 ===== */
.input-area {
  padding: var(--space-4) var(--space-8) var(--space-6);
}
.input-box {
  max-width: 860px;
  margin: 0 auto;
  padding: var(--space-3);
  background: var(--color-paper-1);
  border: var(--rule-hair);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-md);
  transition: border-color var(--dur-fast) var(--ease-out);
}
.input-box:focus-within {
  border-color: var(--color-accent);
  box-shadow: 0 0 0 3px var(--color-accent-soft);
}
.input-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: var(--space-2);
  padding: 0 var(--space-2);
}
.input-hint {
  font-size: var(--text-xs);
  color: var(--color-ink-3);
}
.send-btn {
  border-radius: var(--radius-md);
  padding: 0 var(--space-6);
  font-weight: 600;
}

/* ===== 响应式 ===== */
@media (max-width: 768px) {
  .msg-list {
    padding: var(--space-4);
  }
  .assistant-body {
    max-width: 88%;
  }
  .input-area {
    padding: var(--space-3) var(--space-4) var(--space-4);
  }
}
</style>
