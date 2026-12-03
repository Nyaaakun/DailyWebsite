<script setup lang="ts">
defineProps<{ loading?: boolean; error?: string | null; empty?: boolean; emptyText?: string }>()
</script>

<template>
  <p v-if="loading" class="py-16 text-center text-sm text-muted">載入中…</p>
  <p v-else-if="error" class="py-16 text-center text-sm text-muted">載入失敗：{{ error }}。請確認伺服器有在執行，再重新整理頁面。</p>
  <p v-else-if="empty" class="py-16 text-center text-sm text-muted">{{ emptyText ?? '目前沒有資料' }}</p>
</template>
