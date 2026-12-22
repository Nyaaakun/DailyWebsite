<script setup lang="ts">
import Icon from './Icon.vue'

// Loading shows a placeholder shaped like the content (so the page doesn't jump when data lands),
// errors offer a retry, and empty states say what to expect.
// `@retry` is optional: without a handler, retry reloads the page.
const props = defineProps<{
  loading?: boolean
  error?: string | null
  empty?: boolean
  emptyText?: string
  skeleton?: 'list' | 'article' | 'grid'
  onRetry?: () => void
}>()

function retry() {
  if (props.onRetry) props.onRetry()
  else window.location.reload()
}

const alert = 'M12 8v5m0 3.5v.01M10.3 3.9 2.6 17.2A2 2 0 0 0 4.3 20h15.4a2 2 0 0 0 1.7-2.8L13.7 3.9a2 2 0 0 0-3.4 0Z'
const inbox = 'M4 13h4l1.5 3h5L16 13h4M4 13l2.5-8h11l2.5 8v6H4v-6Z'
</script>

<template>
  <div v-if="loading" role="status" aria-label="載入中" class="animate-pulse py-2">
    <template v-if="skeleton === 'article'">
      <div class="h-8 w-4/5 rounded bg-surface-2" />
      <div class="mt-3 h-4 w-1/3 rounded bg-surface-2" />
      <div v-for="n in 8" :key="n" class="mt-4 h-4 rounded bg-surface-2" :class="n % 3 === 0 ? 'w-2/3' : 'w-full'" />
    </template>
    <div v-else-if="skeleton === 'grid'" class="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
      <div v-for="n in 7" :key="n" class="space-y-2">
        <div class="h-5 w-1/2 rounded bg-surface-2" />
        <div v-for="m in 3" :key="m" class="h-14 rounded-md bg-surface-2" />
      </div>
    </div>
    <template v-else>
      <div v-for="n in 4" :key="n" class="border-b border-line py-4 last:border-b-0">
        <div class="h-5 rounded bg-surface-2" :class="n % 2 ? 'w-3/4' : 'w-2/3'" />
        <div class="mt-2.5 h-3.5 w-full rounded bg-surface-2" />
        <div class="mt-2 h-3.5 w-1/2 rounded bg-surface-2" />
      </div>
    </template>
    <span class="sr-only">載入中…</span>
  </div>

  <div v-else-if="error" role="alert" class="flex flex-col items-center py-14 text-center">
    <span class="grid size-12 place-items-center rounded-full bg-today-soft text-today">
      <Icon :d="alert" :size="24" />
    </span>
    <p class="mt-3 font-semibold">載入失敗</p>
    <p class="mt-1 max-w-sm text-sm text-muted">{{ error }}。可能是網路斷線或伺服器暫時沒有回應。</p>
    <button
      type="button"
      class="mt-4 rounded-full border border-line px-4 py-1 text-sm text-muted transition hover:border-accent hover:text-accent"
      @click="retry"
    >重試</button>
  </div>

  <div v-else-if="empty" class="flex flex-col items-center py-14 text-center">
    <span class="grid size-12 place-items-center rounded-full bg-surface-2 text-muted">
      <Icon :d="inbox" :size="24" />
    </span>
    <p class="mt-3 max-w-sm text-sm text-muted">{{ emptyText ?? '目前沒有資料' }}</p>
  </div>
</template>
