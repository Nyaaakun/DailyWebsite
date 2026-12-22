<script setup lang="ts">
import type { Tracked } from '../api/types'
import AnimeCard from './AnimeCard.vue'

defineProps<{ data: Tracked }>()
defineEmits<{ open: [id: number] }>()
</script>

<template>
  <div>
    <div v-if="!data.total" class="rounded-lg bg-surface px-6 py-12 text-center shadow-[0_1px_0_var(--border)]">
      <p class="font-serif text-lg font-semibold">還沒有追蹤任何作品</p>
      <p class="mt-1 text-sm text-muted">點開作品資訊卡，按「追蹤這部作品」就會出現在這裡。</p>
    </div>

    <section v-for="s in data.seasons" :key="s.key" class="mb-6 rounded-lg bg-surface px-4 py-4 shadow-[0_1px_0_var(--border)] md:px-5">
      <header class="mb-2 flex items-baseline gap-3 border-b border-fg/80 pb-2">
        <h2 class="font-serif text-xl font-black">{{ s.label }}</h2>
        <span class="text-sm text-muted">{{ s.months }}</span>
        <span class="ml-auto text-sm text-muted tabular-nums">{{ s.items.length }} 部</span>
      </header>
      <div class="grid gap-x-4 gap-y-0.5 sm:grid-cols-2 lg:grid-cols-3">
        <div v-for="i in s.items" :key="i.id">
          <AnimeCard :item="i" show-rating @open="$emit('open', $event)" />
        </div>
      </div>
    </section>

    <p v-if="data.total" class="mt-2 text-xs leading-relaxed text-muted">
      依開始播放季度排列（最新在上），同一季依評價高低排序，未評價的排在最後。季度以首播日判斷；沒有首播日的作品，以第一次匯入的日期推算。
    </p>
  </div>
</template>
