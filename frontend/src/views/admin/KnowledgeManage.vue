<template>
  <div class="knowledge-manage">
    <!-- 顶部统计卡片 -->
    <el-row :gutter="16" class="stats-row">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value">{{ stats.doc_count || 0 }}</div>
          <div class="stat-label">文档总数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value">{{ stats.chunk_count || 0 }}</div>
          <div class="stat-label">切片总数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value">{{ stats.vector_count || 0 }}</div>
          <div class="stat-label">向量数量</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value">{{ formatSize(stats.total_size) }}</div>
          <div class="stat-label">总占用空间</div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 文档列表卡片 -->
    <el-card class="doc-card">
      <template #header>
        <div class="card-header">
          <span>知识库文档</span>
          <div class="header-actions">
            <!-- 上传 -->
            <el-upload
              :show-file-list="false"
              :http-request="handleUpload"
              accept=".pdf,.docx,.md,.txt"
              multiple
            >
              <el-button type="primary" :icon="Upload" :loading="uploading">上传文档</el-button>
            </el-upload>
            <span class="upload-tip">支持 PDF / Word / Markdown / TXT，≤20MB</span>
          </div>
        </div>
      </template>

      <!-- 筛选栏 -->
      <div class="filter-bar">
        <el-input
          v-model="keyword"
          placeholder="搜索文件名..."
          size="small"
          clearable
          style="width: 220px"
          @input="onSearch"
        />
        <el-select v-model="statusFilter" placeholder="全部状态" size="small" clearable style="width: 140px" @change="loadDocs(1)">
          <el-option label="处理中" value="processing" />
          <el-option label="已完成" value="ready" />
          <el-option label="失败" value="failed" />
        </el-select>
      </div>

      <!-- 文档表格 -->
      <el-table :data="docs" v-loading="loading" stripe>
        <el-table-column prop="filename" label="文件名" min-width="260" show-overflow-tooltip />
        <el-table-column prop="file_type" label="类型" width="80">
          <template #default="{ row }">
            <el-tag size="small">{{ row.file_type.toUpperCase() }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="file_size" label="大小" width="100">
          <template #default="{ row }">{{ formatSize(row.file_size) }}</template>
        </el-table-column>
        <el-table-column prop="chunk_count" label="切片数" width="90" />
        <el-table-column prop="status" label="状态" width="110">
          <template #default="{ row }">
            <el-tag v-if="row.status === 'ready'" type="success" size="small">已完成</el-tag>
            <el-tag v-else-if="row.status === 'failed'" type="danger" size="small" :title="row.error_message">失败</el-tag>
            <el-tag v-else type="warning" size="small">
              <span v-if="row.status === 'processing'">处理中...</span>
              <span v-else>排队中</span>
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="showDetail(row)">切片</el-button>
            <el-button link type="danger" size="small" @click="confirmDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next"
          @current-change="loadDocs"
          @size-change="loadDocs(1)"
        />
      </div>
    </el-card>

    <!-- 切片详情抽屉 -->
    <el-drawer v-model="detailVisible" :title="detailDoc?.filename || '切片详情'" size="50%">
      <div class="chunk-list">
        <el-empty v-if="!chunks.length" description="该文档暂无切片" />
        <el-card v-for="c in chunks" :key="c.id" class="chunk-item" shadow="never">
          <div class="chunk-meta">
            <span>#{{ c.chunk_index + 1 }}</span>
            <el-tag v-if="c.heading" size="small" type="info">{{ c.heading }}</el-tag>
            <span v-if="c.page_number">第 {{ c.page_number }} 页</span>
            <span class="chunk-len">{{ c.char_count }} 字</span>
          </div>
          <div class="chunk-content">{{ c.content }}</div>
        </el-card>
        <el-pagination
          v-if="chunks.length"
          v-model:current-page="chunkPage"
          :total="chunkTotal"
          :page-size="chunkPageSize"
          layout="prev, pager, next"
          small
          class="chunk-pagination"
          @current-change="loadChunks"
        />
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, onMounted, reactive } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Upload } from '@element-plus/icons-vue'
import { knowledgeApi } from '@/api/knowledge'

const loading = ref(false)
const docs = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const keyword = ref('')
const statusFilter = ref('')
const uploading = ref(false)

// 统计
const stats = ref({ doc_count: 0, chunk_count: 0, vector_count: 0, total_size: 0 })

// 切片详情
const detailVisible = ref(false)
const detailDoc = ref(null)
const chunks = ref([])
const chunkTotal = ref(0)
const chunkPage = ref(1)
const chunkPageSize = ref(10)

// 文件大小格式化
const formatSize = (bytes) => {
  if (!bytes) return '0 B'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

// 加载文档列表
const loadDocs = async (p = 1) => {
  loading.value = true
  try {
    const res = await knowledgeApi.list({
      page: p,
      page_size: pageSize.value,
      status: statusFilter.value || undefined,
      keyword: keyword.value || undefined
    })
    docs.value = res.data.list
    total.value = res.data.total
    page.value = p
  } finally {
    loading.value = false
  }
}

// 加载统计
const loadStats = async () => {
  const res = await knowledgeApi.stats()
  stats.value = res.data
}

// 上传
const handleUpload = async ({ file }) => {
  uploading.value = true
  try {
    await knowledgeApi.upload(file)
    ElMessage.success(`「${file.name}」上传成功，后台处理中`)
    loadDocs(1)
    // 轮询等待处理完成（后台任务）
    pollDocStatus()
  } catch (e) {
    // 错误已提示
  } finally {
    uploading.value = false
  }
}

// 轮询文档状态（直到没有 processing 中的文档）
const pollDocStatus = async () => {
  const check = async () => {
    const res = await knowledgeApi.list({ page: 1, page_size: 20 })
    const hasPending = res.data.list.some((d) => d.status === 'uploading' || d.status === 'processing')
    if (hasPending) {
      setTimeout(check, 3000)
    } else {
      loadDocs(1)
      loadStats()
      ElMessage.success('文档处理完成')
    }
  }
  setTimeout(check, 3000)
}

// 删除
const confirmDelete = async (row) => {
  try {
    await ElMessageBox.confirm(`确定删除文档「${row.filename}」吗？其全部切片和向量将被删除`, '删除确认', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消'
    })
    await knowledgeApi.remove(row.id)
    ElMessage.success('文档已删除')
    loadDocs(1)
    loadStats()
  } catch (e) {
    // 用户取消
  }
}

// 切片详情
const showDetail = async (row) => {
  detailDoc.value = row
  chunkPage.value = 1
  detailVisible.value = true
  loadChunks(1)
}

const loadChunks = async (p = 1) => {
  if (!detailDoc.value) return
  const res = await knowledgeApi.chunks(detailDoc.value.id, { page: p, page_size: chunkPageSize.value })
  chunks.value = res.data.list
  chunkTotal.value = res.data.total
}

// 搜索
let searchTimer = null
const onSearch = () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => loadDocs(1), 300)
}

onMounted(() => {
  loadDocs(1)
  loadStats()
})
</script>

<style scoped>
.knowledge-manage {
  padding: var(--space-6);
}
.stats-row {
  margin-bottom: var(--space-6);
}
.stat-card {
  text-align: center;
  border-radius: var(--radius-lg) !important;
  transition: transform var(--dur-normal) var(--ease-out), box-shadow var(--dur-normal) var(--ease-out);
}
.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-md) !important;
}
.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: var(--color-accent);
  font-family: var(--font-display);
  letter-spacing: -0.02em;
}
.stat-label {
  margin-top: 4px;
  font-size: 13px;
  color: var(--color-ink-3);
}
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 600;
  color: var(--color-ink-1);
}
.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}
.upload-tip {
  font-size: 12px;
  color: var(--color-ink-3);
}
.filter-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 14px;
}
.pagination {
  display: flex;
  justify-content: flex-end;
  margin-top: 14px;
}
.chunk-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.chunk-item {
  border-radius: var(--radius-md);
  border: var(--rule-hair);
}
.chunk-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12px;
  color: var(--color-ink-3);
  margin-bottom: 8px;
}
.chunk-len {
  margin-left: auto;
}
.chunk-content {
  font-size: 13px;
  line-height: 1.7;
  color: var(--color-ink-2);
  white-space: pre-wrap;
}
.chunk-pagination {
  display: flex;
  justify-content: center;
  margin-top: 12px;
}
</style>
