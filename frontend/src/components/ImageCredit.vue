<script setup lang="ts">
import { computed } from 'vue'

// "圖片：site.com" over the corner of a picture: where the picture is loaded from (it is not stored here).
const props = defineProps<{ url: string }>()
const host = computed(() => {
  try {
    return new URL(props.url).hostname.replace(/^www\./, '')
  } catch {
    return ''
  }
})
</script>

<template>
  <span
    v-if="host"
    class="pointer-events-none absolute right-1.5 bottom-1.5 max-w-[70%] truncate rounded bg-black/55 px-1.5 py-0.5 text-[10px] leading-tight text-white/90"
    :title="`圖片來源：${host}`"
  >圖片：{{ host }}</span>
</template>
