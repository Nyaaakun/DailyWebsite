<script setup lang="ts">
import type { AnimeCard } from '../api/types'
import { formatEpisode, formatShort } from '../utils/date'

defineProps<{ item: AnimeCard }>()
defineEmits<{ open: [id: number] }>()
</script>

<template>
  <button
    type="button"
    class="relative flex h-[4.5rem] w-full flex-col justify-between rounded-xl border px-3 py-2 text-left transition hover:-translate-y-px hover:shadow-sm"
    :class="[
      item.is_tracked ? 'border-accent bg-accent-soft border-l-4' : 'border-line bg-surface',
      item.is_stale && 'opacity-45 grayscale',
    ]"
    :title="item.title"
    @click="$emit('open', item.id)"
  >
    <span class="line-clamp-2 text-sm leading-snug" :class="item.is_tracked && 'font-semibold'">{{ item.title }}</span>
    <span class="block text-[11px] text-muted">
      {{ item.latest_episode ? formatEpisode(item.latest_episode) : `最後更新 ${formatShort(item.last_updated_date)}` }}
    </span>
  </button>
</template>
