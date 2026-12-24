<script setup lang="ts">
import { computed } from 'vue'
import type { Tracked } from '../api/types'
import AnimePoster from './AnimePoster.vue'

// mode "tracked": your tracked shows with ratings, by season.
// mode "all": every show by season, tracked ones marked blue.
// mode "recent": this season's shows plus anything updated in the last 30 days, one list by latest update.
const props = defineProps<{ data: Tracked; mode?: 'tracked' | 'all' | 'recent' }>()
const all = computed(() => props.mode === 'all' || props.mode === 'recent')
const recent = computed(() => props.mode === 'recent')
defineEmits<{ open: [id: number] }>()

// "2026 秋季" → year and the one-character season name, which becomes the big tab beside each season.
const parts = (label: string) => {
  const [year, name = ''] = label.split(' ')
  return { year, name: name.replace('季', '') }
}

const now = new Date()
const currentKey = `${now.getFullYear()}-${Math.floor(now.getMonth() / 3) + 1}`

const shown = computed(() => (recent.value ? recentItems.value : props.data.seasons.flatMap((s) => s.items)))
const trackedCount = computed(() => shown.value.filter((i) => i.is_tracked).length)
const rated = computed(() => props.data.seasons.flatMap((s) => s.items).filter((i) => i.rating))
const RECENT_DAYS = 30
const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
const cutoff = iso(new Date(now.getFullYear(), now.getMonth(), now.getDate() - RECENT_DAYS))
const recentItems = computed(() =>
  props.data.seasons
    .flatMap((s) => (s.key === currentKey ? s.items : s.items.filter((i) => i.last_updated_date >= cutoff)))
    .sort((a, b) => b.last_updated_date.localeCompare(a.last_updated_date) || a.title.localeCompare(b.title, 'zh-Hant')),
)
// 當季動畫 grouped by update date, newest first (recentItems is already in that order).
const WEEKDAY_NAMES = ['週日', '週一', '週二', '週三', '週四', '週五', '週六']
const recentDays = computed(() => {
  const days: { date: string; items: typeof recentItems.value }[] = []
  for (const i of recentItems.value) {
    const last = days[days.length - 1]
    if (last?.date === i.last_updated_date) last.items.push(i)
    else days.push({ date: i.last_updated_date, items: [i] })
  }
  return days
})
const todayIso = iso(now)
const dayParts = (d: string) => {
  const [y, m, day] = d.split('-').map(Number)
  return { day, month: `${m} 月`, weekday: WEEKDAY_NAMES[new Date(y, m - 1, day).getDay()] }
}
const average = computed(() =>
  rated.value.length ? (rated.value.reduce((n, i) => n + (i.rating ?? 0), 0) / rated.value.length).toFixed(1) : null,
)
</script>

<template>
  <div>
    <div v-if="!shown.length" class="rounded-lg bg-surface px-6 py-14 text-center shadow-[0_1px_0_var(--border)] ring-1 ring-line">
      <template v-if="all"><p class="font-serif text-lg font-semibold">{{ recent ? `這一季和最近 ${RECENT_DAYS} 天都沒有更新的作品` : "還沒有任何作品" }}</p></template>
      <template v-else>
        <p class="font-serif text-lg font-semibold">還沒有追蹤任何作品</p>
        <p class="mt-1 text-sm text-muted">點開作品資訊卡，按「追蹤這部作品」就會出現在這裡。</p>
      </template>
    </div>

    <template v-else>
      <p class="mb-6 flex flex-wrap items-baseline gap-x-5 gap-y-1 text-sm text-muted">
        <span>共 <strong class="font-serif text-lg text-fg tabular-nums">{{ shown.length }}</strong> 部</span>
        <span v-if="all">追蹤 <strong class="font-serif text-lg text-accent tabular-nums">{{ trackedCount }}</strong> 部</span>
        <span v-if="!all">已評分 <strong class="font-serif text-lg text-fg tabular-nums">{{ rated.length }}</strong> 部</span>
        <span v-if="!all && average">平均 <strong class="font-serif text-lg text-amber-500 tabular-nums">★ {{ average }}</strong></span>
      </p>

      <ol v-if="recent" class="relative">
        <span aria-hidden="true" class="absolute top-2 bottom-2 left-[2.5rem] hidden w-px bg-line md:block" />
        <li
          v-for="d in recentDays"
          :key="d.date"
          class="relative mb-10 md:grid md:grid-cols-[5rem_minmax(0,1fr)] md:gap-6"
        >
          <!-- date tab -->
          <div class="mb-3 md:mb-0">
            <div class="flex w-full items-baseline border-b border-line pb-2 md:sticky md:top-20 md:flex-col md:items-center md:border-0 md:bg-bg md:py-1">
              <span
                class="font-serif text-4xl leading-none font-black tabular-nums md:text-5xl"
                :class="d.date === todayIso && 'text-today'"
              >{{ dayParts(d.date).day }}</span>
              <span class="ml-2 text-sm font-medium md:mt-1.5 md:ml-0">{{ dayParts(d.date).month }}</span>
              <span class="ml-1.5 text-xs text-muted md:ml-0">{{ d.date === todayIso ? '今天' : dayParts(d.date).weekday }}</span>
              <span class="ml-auto text-xs text-muted tabular-nums md:mt-1 md:ml-0">{{ d.items.length }} 部</span>
            </div>
          </div>
          <div class="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5">
            <AnimePoster v-for="i in d.items" :key="i.id" :item="i" marked @open="$emit('open', $event)" />
          </div>
        </li>
      </ol>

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

      <p v-if="recent" class="mt-2 text-xs leading-relaxed text-muted md:pl-[6.5rem]">
        列出這一季開播的作品，以及 {{ RECENT_DAYS }} 天內有更新的作品，依最後更新日期分組，最近更新的在上面。藍框、右上角有書籤的是你追蹤的作品。
      </p>
      <p v-else class="mt-2 text-xs leading-relaxed text-muted md:pl-[6.5rem]">
        <template v-if="all">列出曾經匯入的所有作品（包含週期表已隱藏的），依開始播放季度排列（最新在上），同一季依最後更新日期排序（最近更新的在前）。藍框、右上角有書籤的是你追蹤的作品。</template>
        <template v-else>依開始播放季度排列（最新在上），同一季依評價高低排序，未評價的排在最後。</template>
        季度以首播日判斷；沒有首播日的作品，以第一次匯入的日期推算。
      </p>
    </template>
  </div>
</template>
