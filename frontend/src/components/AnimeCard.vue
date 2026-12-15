<script setup lang="ts">
import type { AnimeCard } from '../api/types'
import { formatEpisode, formatShort } from '../utils/date'

defineProps<{ item: AnimeCard; showRating?: boolean }>()
defineEmits<{ open: [id: number] }>()
</script>

<template>
  <button
    type="button"
    class="relative flex h-[4.5rem] w-full flex-col justify-between rounded-md border px-3 py-2 text-left transition-colors hover:border-accent"
    :class="[
      item.is_tracked ? 'border-accent bg-accent-soft border-l-4' : 'border-line bg-surface',
      item.is_stale && 'opacity-45 grayscale',
    ]"
    :title="item.title"
    @click="$emit('open', item.id)"
  >
    <span class="line-clamp-2 text-sm leading-snug" :class="item.is_tracked && 'font-semibold'">{{ item.title }}</span>
    <span class="flex items-center justify-between gap-2 text-[11px] text-muted">
      <span class="truncate">{{ item.latest_episode ? formatEpisode(item.latest_episode) : `最後更新 ${formatShort(item.last_updated_date)}` }}</span>
      <template v-if="showRating">
        <span v-if="item.rating" class="shrink-0 font-medium text-amber-500" :aria-label="`評分 ${item.rating} 星`">★ {{ item.rating }}</span>
        <span v-else class="shrink-0">未評價</span>
      </template>
    </span>
  </button>
</template>
