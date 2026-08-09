<template>
  <aside class="sidebar">
    <div class="sidebar-header">
      <el-button type="primary" class="new-btn" :icon="Plus" @click="createConversation">
        新建会话
      </el-button>
    </div>

    <div class="sidebar-search">
      <el-input v-model="keyword" placeholder="搜索会话…" size="default" clearable :prefix-icon="Search" @input="onSearch" />
    </div>

    <div class="sidebar-list" v-loading="conversationStore.loading">
      <el-empty v-if="!conversationStore.loading && conversationStore.conversations.length === 0" description="暂无会话，点击上方按钮开始提问" :image-size="56" />

      <div
        v-for="conv in conversationStore.conversations"
        :key="conv.id"
        class="conv-item"
        :class="{ active: conv.id === conversationStore.currentId }"
        @click="selectConversation(conv.id)"
        @dblclick="openRename(conv)"
      >
        <div class="conv-title">{{ conv.title }}</div>
        <div class="conv-meta">
          <span class="conv-time">{{ formatTime(conv.updated_at) }}</span>
          <span class="conv-actions">
            <el-icon class="action-icon" title="重命名" @click.stop="openRename(conv)"><Edit /></el-icon>
            <el-icon class="action-icon danger" title="删除" @click.stop="confirmDelete(conv)"><Delete /></el-icon>
          </span>
        </div>
      </div>

      <div v-if="hasMore" class="load-more" @click="loadMore">
        <span>加载更多</span>
      </div>
    </div>

    <el-dialog v-model="renameVisible" title="重命名会话" width="360px" destroy-on-close>
      <el-input v-model="renameTitle" maxlength="200" placeholder="输入新标题" />
      <template #footer>
        <el-button @click="renameVisible = false">取消</el-button>
        <el-button type="primary" @click="submitRename">确定</el-button>
      </template>
    </el-dialog>
  </aside>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search, Edit, Delete } from '@element-plus/icons-vue'
import { useConversationStore } from '@/stores/conversation'
import { useChatStore } from '@/stores/chat'

const conversationStore = useConversationStore()
const chatStore = useChatStore()

const keyword = ref('')
const renameVisible = ref(false)
const renameTitle = ref('')
const renameTarget = ref(null)

const hasMore = computed(() => conversationStore.conversations.length < conversationStore.total)

onMounted(() => {
  conversationStore.load(1)
})

const createConversation = async () => {
  const conv = await conversationStore.create()
  conversationStore.select(conv.id)
  chatStore.reset()
}

const selectConversation = async (id) => {
  if (conversationStore.currentId === id) return
  if (chatStore.streaming) {
    ElMessage.warning('当前回答正在生成中，请稍候')
    return
  }
  conversationStore.select(id)
  await chatStore.loadHistory(id)
}

const openRename = (conv) => {
  renameTarget.value = conv
  renameTitle.value = conv.title
  renameVisible.value = true
}
const submitRename = async () => {
  if (!renameTitle.value.trim()) {
    ElMessage.warning('标题不能为空')
    return
  }
  await conversationStore.rename(renameTarget.value.id, renameTitle.value.trim())
  renameVisible.value = false
  ElMessage.success('已重命名')
}

const confirmDelete = async (conv) => {
  try {
    await ElMessageBox.confirm(`确定删除会话「${conv.title}」吗？该操作不可恢复`, '删除确认', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消'
    })
    await conversationStore.remove(conv.id)
    chatStore.reset()
    ElMessage.success('会话已删除')
  } catch (e) {
    // 用户取消
  }
}

let searchTimer = null
const onSearch = () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => conversationStore.load(1, keyword.value), 300)
}

const loadMore = async () => {
  await conversationStore.load(conversationStore.page + 1, conversationStore.keyword)
}

const formatTime = (ts) => {
  const d = new Date(ts)
  const now = new Date()
  const diff = now - d
  if (diff < 3600 * 1000) return `${Math.max(1, Math.round(diff / 60000))}分钟前`
  if (diff < 24 * 3600 * 1000) return `${Math.round(diff / 3600 / 1000)}小时前`
  return d.toLocaleDateString('zh-CN')
}
</script>

<style scoped>
.sidebar {
  width: 272px;
  min-width: 272px;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--color-paper-1);
  border-right: var(--rule-hair);
}
.sidebar-header {
  padding: var(--space-4);
  padding-bottom: var(--space-3);
}
.new-btn {
  width: 100%;
  height: 40px;
  font-weight: 600;
  border-radius: var(--radius-md);
}
.sidebar-search {
  padding: 0 var(--space-4) var(--space-3);
}
.sidebar-list {
  flex: 1;
  overflow-y: auto;
  padding: 0 var(--space-2) var(--space-4);
}
.conv-item {
  padding: var(--space-3) var(--space-3);
  margin-bottom: 2px;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background var(--dur-fast) var(--ease-out);
}
.conv-item:hover {
  background: var(--color-paper-2);
}
.conv-item.active {
  background: var(--color-accent-soft);
}
.conv-title {
  font-size: var(--text-sm);
  color: var(--color-ink-1);
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.conv-item.active .conv-title {
  color: var(--color-accent);
}
.conv-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 3px;
  font-size: var(--text-xs);
  color: var(--color-ink-3);
}
.conv-actions {
  display: none;
  gap: var(--space-2);
}
.conv-item:hover .conv-actions {
  display: flex;
}
.action-icon {
  cursor: pointer;
  color: var(--color-ink-3);
  font-size: 13px;
  transition: color var(--dur-fast);
}
.action-icon:hover {
  color: var(--color-accent);
}
.action-icon.danger:hover {
  color: var(--color-danger);
}
.load-more {
  text-align: center;
  padding: var(--space-3);
  font-size: var(--text-xs);
  color: var(--color-accent);
  cursor: pointer;
  transition: color var(--dur-fast);
}
.load-more:hover {
  color: var(--color-accent-hover);
}
</style>
