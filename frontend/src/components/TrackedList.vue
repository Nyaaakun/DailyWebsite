<script setup lang="ts">
import { computed } from 'vue'
import type { Tracked } from '../api/types'
import AnimePoster from './AnimePoster.vue'

// mode "tracked": your tracked shows with ratings; mode "all": every show, tracked ones marked blue.
const props = defineProps<{ data: Tracked; mode?: 'tracked' | 'all' }>()
const all = computed(() => props.mode === 'all')
defineEmits<{ open: [id: number] }>()

// "2026 秋季" → year and the one-character season name, which becomes the big tab beside each season.
const parts = (label: string) => {
  const [year, name = ''] = label.split(' ')
  return { year, name: name.replace('季', '') }
}

const now = new Date()
const currentKey = `${now.getFullYear()}-${Math.floor(now.getMonth() / 3) + 1}`

const trackedCount = computed(() => props.data.seasons.flatMap((s) => s.items).filter((i) => i.is_tracked).length)
const rated = computed(() => props.data.seasons.flatMap((s) => s.items).filter((i) => i.rating))
// All-shows mode: one list, most recently updated first (no season groups).
const byUpdate = computed(() =>
  props.data.seasons
    .flatMap((s) => s.items)
    .sort((a, b) => b.last_updated_date.localeCompare(a.last_updated_date) || a.title.localeCompare(b.title, 'zh-Hant')),
)
const average = computed(() =>
  rated.value.length ? (rated.value.reduce((n, i) => n + (i.rating ?? 0), 0) / rated.value.length).toFixed(1) : null,
)
</script>

<template>
  <div>
    <div v-if="!data.total" class="rounded-lg bg-surface px-6 py-14 text-center shadow-[0_1px_0_var(--border)] ring-1 ring-line">
      <template v-if="all"><p class="font-serif text-lg font-semibold">還沒有任何作品</p></template>
      <template v-else>
        <p class="font-serif text-lg font-semibold">還沒有追蹤任何作品</p>
        <p class="mt-1 text-sm text-muted">點開作品資訊卡，按「追蹤這部作品」就會出現在這裡。</p>
      </template>
    </div>

    <template v-else>
      <p class="mb-6 flex flex-wrap items-baseline gap-x-5 gap-y-1 text-sm text-muted">
        <span>共 <strong class="font-serif text-lg text-fg tabular-nums">{{ data.total }}</strong> 部</span>
        <span v-if="all">追蹤 <strong class="font-serif text-lg text-accent tabular-nums">{{ trackedCount }}</strong> 部</span>
        <span v-if="!all">已評分 <strong class="font-serif text-lg text-fg tabular-nums">{{ rated.length }}</strong> 部</span>
        <span v-if="!all && average">平均 <strong class="font-serif text-lg text-amber-500 tabular-nums">★ {{ average }}</strong></span>
      </p>

      <div v-if="all" class="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5">
        <AnimePoster v-for="i in byUpdate" :key="i.id" :item="i" marked @open="$emit('open', $event)" />
      </div>

      <ol v-else class="relative">
        <!-- the thread joining the seasons (wide screens), same as the news timeline -->
        <span aria-hidden="true" class="absolute top-2 bottom-2 left-[2.5rem] hidden w-px bg-line md:block" />

        <li
          v-for="s in data.seasons"
          :key="s.key"
          class="relative mb-10 md:grid md:grid-cols-[5rem_minmax(0,1fr)] md:gap-6"
        >
          <!-- season tab -->
          <div class="mb-3 md:mb-0">
            <div class="flex w-full items-baseline border-b border-line pb-2 md:sticky md:top-20 md:flex-col md:items-center md:border-0 md:bg-bg md:py-1">
              <span
                class="font-serif text-4xl leading-none font-black md:text-5xl"
                :class="s.key === currentKey && 'text-today'"
              >{{ parts(s.label).name }}</span>
              <span class="ml-2 text-sm font-medium md:mt-1.5 md:ml-0">{{ parts(s.label).year }}</span>
              <span class="ml-1.5 text-xs text-muted md:ml-0">{{ s.months }}</span>
              <span class="ml-auto text-xs text-muted tabular-nums md:mt-1 md:ml-0">{{ s.items.length }} 部</span>
            </div>
          </div>

          <div class="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5">
            <AnimePoster v-for="i in s.items" :key="i.id" :item="i" :show-rating="!all" :marked="all" @open="$emit('open', $event)" />
          </div>
        </li>
      </ol>

      <p v-if="all" class="mt-6 text-xs leading-relaxed text-muted">
        列出曾經匯入的所有作品（包含週期表已隱藏的），依最後更新日期排列，最近更新的在前。藍框、右上角有書籤的是你追蹤的作品。
      </p>
      <p v-else class="mt-2 text-xs leading-relaxed text-muted md:pl-[6.5rem]">
        依開始播放季度排列（最新在上），同一季依評價高低排序，未評價的排在最後。季度以首播日判斷；沒有首播日的作品，以第一次匯入的日期推算。
      </p>
    </template>
  </div>
</template>
