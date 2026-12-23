<script setup lang="ts">
import Icon from './Icon.vue'

// A plain search field: magnifier, input, and a clear button once something is typed.
defineProps<{ placeholder: string }>()
const model = defineModel<string>({ required: true })

const searchIcon = 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14Zm9 16-4-4'
const clearIcon = 'M6 6l12 12M18 6 6 18'
</script>

<template>
  <label class="flex items-center gap-2 rounded-full border border-line bg-surface px-3.5 py-2 transition-colors focus-within:border-accent">
    <Icon :d="searchIcon" :size="16" class="shrink-0 text-muted" />
    <input
      v-model="model"
      type="search"
      :placeholder="placeholder"
      :aria-label="placeholder"
      autocomplete="off"
      class="w-full min-w-0 bg-transparent text-sm outline-none placeholder:text-muted [&::-webkit-search-cancel-button]:hidden"
      @keydown.esc="model = ''"
    />
    <button
      v-if="model"
      type="button"
      class="grid size-5 shrink-0 place-items-center rounded-full text-muted transition hover:bg-surface-2 hover:text-fg"
      aria-label="清除搜尋"
      @click="model = ''"
    ><Icon :d="clearIcon" :size="13" /></button>
  </label>
</template>
