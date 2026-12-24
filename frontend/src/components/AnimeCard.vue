<script setup lang="ts">
import type { AnimeCard } from '../api/types'
import { formatEpisode, formatShort } from '../utils/date'

// A fixed-height tile so every show lines up: title (two lines at most) on top, episode tag at the bottom.
// Tracked shows are tinted blue with a bar on the left; shows missing from the weekday's latest update are faded.
// In the tracked list every show is tracked, so `plain` drops the blue tint there.
const props = defineProps<{ item: AnimeCard; showRating?: boolean; plain?: boolean }>()
const marked = () => props.item.is_tracked && !props.plain
defineEmits<{ open: [id: number] }>()
</script>

<template>
  <button
    type="button"
    class="group relative flex h-[5.75rem] w-full flex-col justify-between overflow-hidden rounded-lg px-3.5 py-3 text-left shadow-[0_1px_0_var(--border)] ring-1 transition hover:-translate-y-0.5 hover:shadow-md hover:ring-accent focus-visible:ring-2 focus-visible:ring-accent focus-visible:outline-none"
    :class="[
      marked() ? 'bg-accent-soft ring-accent/30' : 'bg-surface ring-line',
      item.is_stale && 'opacity-45',
    ]"
    :title="item.title"
    @click="$emit('open', item.id)"
  >
    <span v-if="marked()" aria-hidden="true" class="absolute inset-y-0 left-0 w-1 bg-accent" />
    <span
      class="line-clamp-2 text-[15px] leading-snug group-hover:text-accent"
      :class="marked() ? 'font-semibold' : ''"
    >{{ item.title }}</span>
    <span class="flex w-full items-center justify-between gap-2 text-xs">
      <span
        class="truncate"
        :class="marked() ? 'font-medium text-accent' : 'text-muted'"
      >{{ formatEpisode(item.latest_episode) || `最後更新 ${formatShort(item.last_updated_date)}` }}</span>
      <template v-if="showRating">
        <span v-if="item.rating" class="flex shrink-0 text-[13px] leading-none tracking-[-0.05em]" :aria-label="`評分 ${item.rating} 星`">
          <span v-for="n in 5" :key="n" aria-hidden="true" :class="n <= item.rating ? 'text-amber-400' : 'text-line'">★</span>
        </span>
        <span v-else class="ml-auto shrink-0 text-right text-muted">未評價</span>
      </template>
    </span>
    <span v-if="item.is_tracked" class="sr-only">（追蹤中）</span>
  </button>
</template>
