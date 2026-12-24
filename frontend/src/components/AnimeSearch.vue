<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { api } from '../api/client'
import type { AnimeSearchItem } from '../api/types'
import { formatEpisode, formatShort, WEEKDAYS } from '../utils/date'
import Icon from './Icon.vue'

const emit = defineEmits<{ select: [id: number] }>()

const q = ref('')
const results = ref<AnimeSearchItem[]>([])
const loading = ref(false)
const focused = ref(false)
const active = ref(-1)
const showList = computed(() => focused.value && q.value.trim() !== '')

let timer: number | undefined
let requestId = 0
watch(q, (value) => {
  clearTimeout(timer)
  if (!value.trim()) {
    results.value = []
    loading.value = false
    return
  }
  loading.value = true
  timer = window.setTimeout(async () => {
    const my = ++requestId
    try {
      const r = await api.searchAnime(value.trim())
      if (my !== requestId) return
      results.value = r
      active.value = r.length ? 0 : -1
    } catch {
      if (my === requestId) results.value = []
    } finally {
      if (my === requestId) loading.value = false
    }
  }, 150)
})

function choose(item: AnimeSearchItem) {
  emit('select', item.id)
  focused.value = false
  ;(document.activeElement as HTMLElement | null)?.blur()
}

function onKey(e: KeyboardEvent) {
  if (!showList.value) return
  if (e.key === 'ArrowDown') {
    e.preventDefault()
    active.value = Math.min(active.value + 1, results.value.length - 1)
  } else if (e.key === 'ArrowUp') {
    e.preventDefault()
    active.value = Math.max(active.value - 1, 0)
  } else if (e.key === 'Enter' && results.value[active.value]) {
    e.preventDefault()
    choose(results.value[active.value])
  } else if (e.key === 'Escape') {
    focused.value = false
  }
}

function parts(title: string) {
  const needle = q.value.trim().toLowerCase()
  const i = title.toLowerCase().indexOf(needle)
  if (!needle || i < 0) return [{ text: title, hit: false }]
  return [
    { text: title.slice(0, i), hit: false },
    { text: title.slice(i, i + needle.length), hit: true },
    { text: title.slice(i + needle.length), hit: false },
  ].filter((p) => p.text)
}

const searchIcon = 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14Zm9 16-4-4'
</script>

<template>
  <div class="relative w-full sm:w-72">
    <label class="flex items-center gap-2 rounded-full border border-line bg-surface px-3.5 py-2 focus-within:border-accent">
      <Icon :d="searchIcon" :size="16" class="shrink-0 text-muted" />
      <input
        v-model="q"
        type="search"
        placeholder="搜尋動畫…"
        aria-label="搜尋動畫"
        autocomplete="off"
        class="w-full bg-transparent text-sm outline-none placeholder:text-muted"
        @focus="focused = true"
        @blur="focused = false"
        @keydown="onKey"
      />
    </label>

    <div
      v-if="showList"
      class="absolute inset-x-0 top-full z-30 mt-2 max-h-80 overflow-y-auto rounded-lg border border-line bg-surface p-1.5 shadow-lg"
      role="listbox"
    >
      <p v-if="loading && !results.length" class="px-3 py-3 text-sm text-muted">搜尋中…</p>
      <p v-else-if="!results.length" class="px-3 py-3 text-sm text-muted">找不到「{{ q.trim() }}」</p>
      <button
        v-for="(r, i) in results"
        :key="r.id"
        type="button"
        role="option"
        :aria-selected="i === active"
        class="block w-full rounded-xl px-3 py-2 text-left"
        :class="i === active ? 'bg-surface-2' : ''"
        @mousedown.prevent
        @mouseenter="active = i"
        @click="choose(r)"
      >
        <span class="block truncate text-sm" :class="r.is_tracked && 'font-semibold text-accent'">
          <template v-for="(p, j) in parts(r.title)" :key="j">
            <mark v-if="p.hit" class="rounded bg-accent-soft px-0.5 text-inherit">{{ p.text }}</mark>
            <template v-else>{{ p.text }}</template>
          </template>
        </span>
        <span class="mt-0.5 block text-[11px] text-muted">
          {{ WEEKDAYS[r.weekday] }}
          <template v-if="formatEpisode(r.latest_episode)"> · {{ formatEpisode(r.latest_episode) }}</template>
          · 最後更新 {{ formatShort(r.last_updated_date) }}
          <template v-if="r.is_tracked"> · 追蹤中</template>
        </span>
      </button>
    </div>
  </div>
</template>
