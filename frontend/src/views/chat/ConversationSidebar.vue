<template>
  <aside class="sidebar">
    <!-- 新建会话按钮 -->
    <div class="sidebar-header">
      <el-button type="primary" class="new-btn" :icon="Plus" @click="createConversation">
        新建会话
      </el-button>
    </div>

    <!-- 搜索 -->
    <div class="sidebar-search">
      <el-input v-model="keyword" placeholder="搜索会话..." size="small" clearable :prefix-icon="Search" @input="onSearch" />
    </div>

    <!-- 会话列表 -->
    <div class="sidebar-list" v-loading="conversationStore.loading">
      <el-empty v-if="!conversationStore.loading && conversationStore.conversations.length === 0" description="暂无会话，点击上方按钮开始提问" :image-size="60" />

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
          <span>{{ formatTime(conv.updated_at) }}</span>
          <span class="conv-actions">
            <el-icon class="action-icon" title="重命名" @click.stop="openRename(conv)"><Edit /></el-icon>
            <el-icon class="action-icon danger" title="删除" @click.stop="confirmDelete(conv)"><Delete /></el-icon>
          </span>
        </div>
      </div>

      <!-- 加载更多 -->
      <div v-if="hasMore" class="load-more" @click="loadMore">
        <span>加载更多</span>
      </div>
    </div>

    <!-- 重命名弹窗 -->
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

// 新建会话
const createConversation = async () => {
  const conv = await conversationStore.create()
  conversationStore.select(conv.id)
  chatStore.reset()
}

// 选择会话：加载历史
const selectConversation = async (id) => {
  if (conversationStore.currentId === id) return
  if (chatStore.streaming) {
    ElMessage.warning('当前回答正在生成中，请稍候')
    return
  }
  conversationStore.select(id)
  await chatStore.loadHistory(id)
}

// 重命名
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

// 删除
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

// 搜索
let searchTimer = null
const onSearch = () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => conversationStore.load(1, keyword.value), 300)
}

// 加载更多
const loadMore = async () => {
  await conversationStore.load(conversationStore.page + 1, conversationStore.keyword)
}

// 时间格式化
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
  width: 260px;
  min-width: 260px;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: #fff;
  border-right: 1px solid #e5e7eb;
}
.sidebar-header {
  padding: 14px;
  border-bottom: 1px solid #f0f2f5;
}
.new-btn {
  width: 100%;
}
.sidebar-search {
  padding: 10px 14px;
}
.sidebar-list {
  flex: 1;
  overflow-y: auto;
  padding: 0 8px 12px;
}
.conv-item {
  padding: 10px 12px;
  margin-bottom: 4px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s;
}
.conv-item:hover {
  background: #f5f7fa;
}
.conv-item.active {
  background: #ecf5ff;
}
.conv-title {
  font-size: 14px;
  color: #1f2937;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.conv-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 4px;
  font-size: 12px;
  color: #9ca3af;
}
.conv-actions {
  display: none;
  gap: 6px;
}
.conv-item:hover .conv-actions {
  display: flex;
}
.action-icon {
  cursor: pointer;
  color: #6b7280;
  font-size: 14px;
}
.action-icon:hover {
  color: #409eff;
}
.action-icon.danger:hover {
  color: #f56c6c;
}
.load-more {
  text-align: center;
  padding: 10px;
  font-size: 13px;
  color: #409eff;
  cursor: pointer;
}
.load-more:hover {
  color: #337ecc;
}
</style>
