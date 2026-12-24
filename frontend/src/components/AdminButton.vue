<script setup lang="ts">
import { ref } from 'vue'
import { user } from '../composables/useAuth'

// A small "remove" control shown only to the admin (e.g. after a copyright request). Asks first;
// the server also adds what was removed to the block list so imports don't bring it back.
const props = defineProps<{ label: string; confirm: string; action: () => Promise<unknown> }>()
const emit = defineEmits<{ done: [] }>()
const busy = ref(false)

async function run() {
  if (!window.confirm(`${props.confirm}\n\n移除後之後的匯入也會自動略過；要恢復請到管理頁的「已移除的內容」解除。`)) return
  busy.value = true
  try {
    await props.action()
    emit('done')
  } catch (e) {
    window.alert(`移除失敗：${e instanceof Error ? e.message : String(e)}`)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <button
    v-if="user?.is_admin"
    type="button"
    :disabled="busy"
    class="inline-flex items-center gap-1 rounded-full border border-today/40 bg-surface/90 px-2.5 py-0.5 text-xs text-today transition hover:bg-today-soft disabled:opacity-50"
    :title="`管理者：${label}`"
    @click.stop.prevent="run"
  >{{ busy ? '處理中…' : label }}</button>
</template>
