<template>
  <div class="citation-card">
    <div class="citation-card__header">
      <el-icon><Document /></el-icon>
      <span>{{ citation.doc_name }}</span>
    </div>
    <div class="citation-card__meta">
      <span v-if="citation.heading">📂 {{ citation.heading }}</span>
      <span v-if="citation.page">｜第 {{ citation.page }} 页</span>
      <span v-if="citation.score !== undefined && citation.score !== null">
        ｜匹配度 {{ Math.round(citation.score * 100) }}%
      </span>
    </div>
    <div class="citation-card__snippet">
      {{ citation.snippet || citation.content || '（无预览内容）' }}
    </div>
  </div>
</template>

<script setup>
import { Document } from '@element-plus/icons-vue'

const props = defineProps({
  citation: { type: Object, required: true }
})
</script>
