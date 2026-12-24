<script setup lang="ts">
import { ref } from 'vue'
import type { AnimeCard } from '../api/types'
import { formatEpisode, formatShort } from '../utils/date'
import { featureByKey } from '../features'
import Icon from './Icon.vue'

// A picture-led tile for the season lists. The picture is shown whole (no cropping) over a blurred copy of itself,
// the same way as the ACG page. Without a picture: the anime icon on a tinted panel.
// `marked` outlines tracked shows (all-shows list); `showRating` adds the stars (tracked list).
defineProps<{ item: AnimeCard; showRating?: boolean; marked?: boolean }>()
defineEmits<{ open: [id: number] }>()

const broken = ref(false)
const animeIcon = featureByKey('anime')?.icon ?? ''
const bookmark = 'M6 4h12v16l-6-4-6 4V4Z'
</script>

<template>
  <button
    type="button"
    class="group flex h-full w-full flex-col overflow-hidden rounded-lg bg-surface text-left shadow-[0_1px_0_var(--border)] ring-1 transition hover:-translate-y-0.5 hover:shadow-lg hover:ring-accent focus-visible:ring-2 focus-visible:ring-accent focus-visible:outline-none"
    :class="marked && item.is_tracked ? 'ring-2 ring-accent' : 'ring-line'"
    :title="item.title"
    @click="$emit('open', item.id)"
  >
    <div class="relative aspect-[3/4] w-full overflow-hidden bg-surface-2">
      <template v-if="item.image_url && !broken">
        <img
          :src="item.image_url"
          alt=""
          aria-hidden="true"
          referrerpolicy="no-referrer"
          class="absolute inset-0 size-full scale-110 object-cover opacity-60 blur-xl"
        />
        <img
          :src="item.image_url"
          :alt="`${item.title} 宣傳圖`"
          loading="lazy"
          decoding="async"
          referrerpolicy="no-referrer"
          class="relative size-full object-contain transition duration-300 group-hover:scale-[1.03]"
          @error="broken = true"
        />
      </template>
      <div v-else class="flex size-full items-center justify-center bg-accent-soft text-accent/50">
        <Icon :d="animeIcon" :size="48" />
      </div>

      <span
        v-if="marked && item.is_tracked"
        class="absolute top-2 right-2 grid size-7 place-items-center rounded-full bg-accent text-on-accent shadow"
        aria-label="追蹤中"
      ><Icon :d="bookmark" :size="14" filled /></span>
    </div>

    <div class="flex flex-1 flex-col justify-between gap-1.5 px-3 py-2.5">
      <span class="line-clamp-2 text-[14.5px] leading-snug font-medium group-hover:text-accent">{{ item.title }}</span>
      <span class="flex w-full items-center justify-between gap-2 text-xs">
        <span class="truncate text-muted">{{ formatEpisode(item.latest_episode) || `最後更新 ${formatShort(item.last_updated_date)}` }}</span>
        <template v-if="showRating">
          <span v-if="item.rating" class="flex shrink-0 text-[13px] leading-none tracking-[-0.05em]" :aria-label="`評分 ${item.rating} 星`">
            <span v-for="n in 5" :key="n" aria-hidden="true" :class="n <= item.rating ? 'text-amber-400' : 'text-line'">★</span>
          </span>
          <span v-else class="ml-auto shrink-0 text-right text-muted">未評價</span>
        </template>
      </span>
    </div>
  </button>
</template>
