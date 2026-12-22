<script setup lang="ts">
import { computed, ref } from 'vue'
import { api } from '../api/client'
import type { SubscriptionKind, Subscriptions } from '../api/types'
import Icon from './Icon.vue'

const props = defineProps<{ kind: SubscriptionKind }>()

const state = ref<Subscriptions | null>(null)
const busy = ref(false)
const error = ref<string | null>(null)

api.subscriptions().then((s) => (state.value = s)).catch(() => null)

const on = computed(() => !!state.value?.[props.kind])
const what = computed(() => ({ news: '每日新聞', anime: '追番提醒', acg: 'ACG情報通知' })[props.kind])
const hint = computed(() => {
  const when = { news: '每天新聞匯入後', anime: '每天動畫匯入後', acg: '你追蹤的項目開賣、開始或最後一天的前一天' }[props.kind]
  return on.value ? `${when}會寄${what.value}到你的信箱。按一下取消訂閱。` : `${when}把${what.value}寄到你的信箱。`
})

const mail = 'M4 6h16v12H4zM4 7l8 6 8-6'
const check = 'M5 12.5 10 17l9-10'

async function toggle() {
  busy.value = true
  error.value = null
  try {
    state.value = await api.setSubscription(props.kind, !on.value)
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <span class="inline-flex items-center gap-2">
    <button
      type="button"
      :disabled="busy || !state"
      :aria-pressed="on"
      :title="hint"
      class="inline-flex shrink-0 items-center gap-1.5 rounded-full border px-3.5 py-1 text-sm transition disabled:opacity-50"
      :class="on ? 'border-accent bg-accent-soft text-accent' : 'border-line text-muted hover:border-accent hover:text-accent'"
      @click="toggle"
    >
      <Icon :d="on ? check : mail" :size="16" />
      {{ on ? '已訂閱' : '訂閱 email' }}
    </button>
    <span v-if="error" role="alert" class="text-xs text-today">{{ error }}</span>
  </span>
</template>
