<script setup lang="ts">
import type { AnimeCard } from '../api/types'
import { formatEpisode, formatShort } from '../utils/date'

// One line of the schedule: title, then the latest episode. Tracked shows get a blue mark in the margin;
// shows missing from the weekday's latest update are faded.
defineProps<{ item: AnimeCard; showRating?: boolean }>()
defineEmits<{ open: [id: number] }>()
</script>

<template>
  <button
    type="button"
    class="group relative block w-full border-b border-line py-3 pr-3 pl-4 text-left transition-colors hover:bg-accent-soft focus-visible:bg-accent-soft focus-visible:outline-none"
    :class="item.is_stale && 'opacity-45'"
    :title="item.title"
    @click="$emit('open', item.id)"
  >
    <span v-if="item.is_tracked" aria-hidden="true" class="absolute top-3 bottom-3 left-1 w-[3px] rounded-full bg-accent" />
    <span
      class="line-clamp-2 text-[15px] leading-normal group-hover:text-accent"
      :class="item.is_tracked ? 'font-semibold' : ''"
    >{{ item.title }}</span>
    <span class="mt-1 flex items-center justify-between gap-2 text-xs">
      <span class="truncate" :class="item.is_tracked && item.latest_episode ? 'text-accent' : 'text-muted'">
        {{ item.latest_episode ? formatEpisode(item.latest_episode) : `最後更新 ${formatShort(item.last_updated_date)}` }}
      </span>
      <template v-if="showRating">
        <span v-if="item.rating" class="shrink-0 font-medium text-amber-500" :aria-label="`評分 ${item.rating} 星`">★ {{ item.rating }}</span>
        <span v-else class="shrink-0 text-muted">未評價</span>
      </template>
    </span>
    <span v-if="item.is_tracked" class="sr-only">（追蹤中）</span>
  </button>
</template>
