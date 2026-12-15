<script setup lang="ts">
import type { Tracked } from '../api/types'
import AnimeCard from './AnimeCard.vue'

defineProps<{ data: Tracked }>()
defineEmits<{ open: [id: number] }>()
</script>

<template>
  <div>
    <p v-if="!data.total" class="py-16 text-center text-sm text-muted">
      還沒有追蹤任何作品。點開作品資訊卡，按「追蹤這部作品」就會出現在這裡。
    </p>

    <section v-for="s in data.seasons" :key="s.key" class="mb-8">
      <div class="mb-3 flex items-center gap-3">
        <h2 class="shrink-0 font-serif text-lg font-semibold md:text-xl">{{ s.label }}</h2>
        <span class="shrink-0 text-xs text-muted">{{ s.months }} · {{ s.items.length }} 部</span>
        <div class="h-px flex-1 bg-line" />
      </div>
      <div class="grid grid-cols-2 gap-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
        <AnimeCard v-for="i in s.items" :key="i.id" :item="i" show-rating @open="$emit('open', $event)" />
      </div>
    </section>

    <p v-if="data.total" class="mt-2 text-xs text-muted">
      依開始播放季度排列（最新在上），同一季依評價高低排序，未評價的排在最後。季度以首播日判斷；沒有首播日的作品，以第一次匯入的日期推算。
    </p>
  </div>
</template>
