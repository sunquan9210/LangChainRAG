<template>
  <div class="chat-home">
    <!-- 左侧会话侧栏 -->
    <ConversationSidebar />

    <!-- 右侧聊天区 -->
    <ChatArea />
  </div>
</template>

<script setup>
import ConversationSidebar from './ConversationSidebar.vue'
import ChatArea from './ChatArea.vue'
</script>

<style scoped>
.chat-home {
  display: flex;
  height: 100%;
}
</style>
