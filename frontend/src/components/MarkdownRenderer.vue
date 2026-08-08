<template>
  <div class="markdown-body" v-html="renderedHtml" @click="onBodyClick"></div>
</template>

<script setup>
import { computed } from 'vue'
import MarkdownIt from 'markdown-it'
import hljs from 'highlight.js'

const props = defineProps({
  content: { type: String, default: '' },
  // 点击引用角标时触发，参数为引用编号（数字）
  onCitationClick: { type: Function, default: null }
})

// markdown-it 实例：开启代码高亮
const md = new MarkdownIt({
  html: false,
  linkify: true,
  breaks: true,
  highlight(str, lang) {
    if (lang && hljs.getLanguage(lang)) {
      try {
        return `<pre class="hljs"><code>${hljs.highlight(str, { language: lang, ignoreIllegals: true }).value}</code></pre>`
      } catch (e) { /* 忽略 */ }
    }
    return `<pre class="hljs"><code>${md.utils.escapeHtml(str)}</code></pre>`
  }
})

// 把 [n] 引用标记转成可点击的角标
function renderCitations(html) {
  return html.replace(/\[(\d+)\]/g, (match, num) => {
    return `<sup class="ref-sup" data-citation="${num}">${num}</sup>`
  })
}

const renderedHtml = computed(() => {
  if (!props.content) return ''
  const html = md.render(props.content)
  return renderCitations(html)
})

// 事件委托：点击容器内带 data-citation 的元素时触发
function onBodyClick(event) {
  const target = event.target.closest?.('.ref-sup')
  if (target && props.onCitationClick) {
    const num = parseInt(target.getAttribute('data-citation'), 10)
    props.onCitationClick(num)
  }
}
</script>

<style scoped>
.markdown-body {
  font-size: 14px;
  line-height: 1.7;
  word-break: break-word;
}
.markdown-body :deep(p) {
  margin: 8px 0;
}
.markdown-body :deep(pre) {
  background: #f6f8fa;
  padding: 12px;
  border-radius: 8px;
  overflow-x: auto;
  font-size: 13px;
}
.markdown-body :deep(code) {
  font-family: 'SFMono-Regular', Consolas, 'Courier New', monospace;
}
.markdown-body :deep(ul), .markdown-body :deep(ol) {
  padding-left: 20px;
  margin: 8px 0;
}
.markdown-body :deep(blockquote) {
  border-left: 3px solid #409eff;
  padding-left: 12px;
  color: #6b7280;
  margin: 8px 0;
}
.markdown-body :deep(.ref-sup) {
  cursor: pointer;
}
</style>
