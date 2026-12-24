<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import type { Tracked } from '../api/types'
import AnimeCard from '../components/AnimeCard.vue'
import BackToTop from '../components/BackToTop.vue'
import AnimeDetail from '../components/AnimeDetail.vue'
import AnimeSearch from '../components/AnimeSearch.vue'
import StateMessage from '../components/StateMessage.vue'
import SubscribeButton from '../components/SubscribeButton.vue'
import TrackedList from '../components/TrackedList.vue'
import { useFetch } from '../composables/useFetch'
import { formatShort, WEEKDAYS, WEEKDAYS_SHORT } from '../utils/date'

const route = useRoute()
const router = useRouter()
const { data, loading, error, reload } = useFetch(api.schedule)

type View = 'recent' | 'schedule' | 'tracked' | 'all'
// "當季動畫" (this season and anything updated lately) is the default tab; the others are picked with ?view=.
const VIEWS: View[] = ['schedule', 'tracked', 'all']
const view = computed<View>(() => (VIEWS.includes(route.query.view as View) ? (route.query.view as View) : 'recent'))
const showTracked = computed(() => view.value === 'tracked')
const setView = (v: View) => router.replace({ query: { ...route.query, view: v === 'recent' ? undefined : v } })
const TABS: { key: View; label: string }[] = [
  { key: 'recent', label: '當季動畫' },
  { key: 'schedule', label: '週期表' },
  { key: 'tracked', label: '追蹤清單' },
  { key: 'all', label: '全部作品' },
]

const tracked = ref<Tracked | null>(null)
const trackedError = ref<string | null>(null)
async function loadTracked() {
  trackedError.value = null
  try {
    tracked.value = await api.trackedAnime()
  } catch (e) {
    trackedError.value = e instanceof Error ? e.message : String(e)
  }
}
loadTracked()
watch(showTracked, (on) => on && loadTracked())


// Every show by season (also the source of the 當季動畫 tab): loaded when either tab is opened.
const allShows = ref<Tracked | null>(null)
const allError = ref<string | null>(null)
async function loadAll() {
  allError.value = null
  try {
    allShows.value = await api.allAnime()
  } catch (e) {
    allError.value = e instanceof Error ? e.message : String(e)
  }
}
watch(view, (v) => (v === 'all' || v === 'recent') && loadAll(), { immediate: true })

function onChanged() {
  reload()
  loadTracked()
  if (view.value === 'all' || view.value === 'recent') loadAll()
}

const trackedOnly = ref(false)
const selectedDay = ref(0)
watch(data, (d) => { if (d) selectedDay.value = d.today_weekday }, { once: true })

const columns = computed(() =>
  (data.value?.columns ?? []).map((c) => ({
    ...c,
    items: trackedOnly.value ? c.items.filter((i) => i.is_tracked) : c.items,
  })),
)

const openId = computed(() => (route.query.id ? Number(route.query.id) : null))
const open = (id: number) => router.push({ query: { ...route.query, id } })
function close() {
  if (window.history.state?.back) router.back()
  else router.replace({ query: { ...route.query, id: undefined } })
}
</script>

<template>
  <div>
    <div class="mb-5 flex flex-wrap items-center gap-3">
      <h1 class="w-full font-serif text-2xl font-semibold md:text-3xl">動畫</h1>

      <div class="flex rounded-full border border-line bg-surface p-0.5 text-sm" role="tablist">
        <button
          v-for="t in TABS"
          :key="t.key"
          type="button"
          role="tab"
          :aria-selected="view === t.key"
          class="rounded-full px-3.5 py-1 transition"
          :class="view === t.key ? 'bg-accent font-medium text-on-accent' : 'text-muted hover:text-fg'"
          @click="setView(t.key)"
        >{{ t.label }}</button>
      </div>

      <div class="order-last flex w-full items-center gap-2 sm:order-none sm:ml-auto sm:w-auto">
        <AnimeSearch class="min-w-0 flex-1 sm:w-64 sm:flex-none" @select="open" />
        <button
          v-if="view === 'schedule'"
          type="button"
          :aria-pressed="trackedOnly"
          class="shrink-0 rounded-full border px-3.5 py-1.5 text-sm transition"
          :class="trackedOnly ? 'border-accent bg-accent-soft text-accent' : 'border-line bg-surface text-muted hover:text-fg'"
          @click="trackedOnly = !trackedOnly"
        >只看追蹤</button>
      </div>

      <SubscribeButton kind="anime" />
    </div>

    <template v-if="showTracked">
      <StateMessage :loading="!tracked && !trackedError" :error="trackedError" @retry="loadTracked" />
      <TrackedList v-if="tracked" :data="tracked" @open="open" />
    </template>

    <template v-if="view === 'all' || view === 'recent'">
      <StateMessage :loading="!allShows && !allError" :error="allError" skeleton="grid" @retry="loadAll" />
      <TrackedList v-if="allShows" :data="allShows" :mode="view" @open="open" />
    </template>

    <StateMessage v-if="view === 'schedule'" :loading="loading && !data" :error="error" skeleton="grid" @retry="reload" />

    <template v-if="data && view === 'schedule'">
      <!-- Wide screens: seven lanes, one per weekday; today's lane is tinted. -->
      <div class="hidden gap-3 xl:grid xl:grid-cols-7">
        <section
          v-for="c in columns"
          :key="c.weekday"
          class="min-w-0 rounded-xl p-2 pb-3"
          :class="c.weekday === data.today_weekday ? 'bg-today-soft/60' : 'bg-surface-2/40'"
        >
          <header class="mb-2 px-1 pt-1 pb-2 text-center">
            <p class="font-serif text-xl font-black" :class="c.weekday === data.today_weekday && 'text-today'">
              {{ WEEKDAYS[c.weekday] }}
            </p>
            <p class="mt-0.5 text-[11px] text-muted">
              <template v-if="c.weekday === data.today_weekday">今天</template>
              <template v-else-if="c.latest_import_date">{{ formatShort(c.latest_import_date) }} 更新</template>
              <template v-else>&nbsp;</template>
            </p>
          </header>
          <div class="space-y-2">
            <AnimeCard v-for="i in c.items" :key="i.id" :item="i" @open="open" />
            <p v-if="!c.items.length" class="py-6 text-center text-xs text-muted">沒有作品</p>
          </div>
        </section>
      </div>

      <!-- Phones, tablets and laptops: pick a weekday, then that day's tiles. -->
      <div class="xl:hidden">
        <div class="mb-5 grid grid-cols-7 gap-1.5" role="tablist" aria-label="星期">
          <button
            v-for="c in columns"
            :key="c.weekday"
            type="button"
            role="tab"
            :aria-selected="selectedDay === c.weekday"
            class="relative flex flex-col items-center rounded-lg py-2 shadow-[0_1px_0_var(--border)] transition"
            :class="selectedDay === c.weekday
              ? (c.weekday === data.today_weekday ? 'bg-today text-white' : 'bg-accent text-on-accent')
              : 'bg-surface text-fg hover:text-accent'"
            @click="selectedDay = c.weekday"
          >
            <span class="font-serif text-lg leading-tight font-black">{{ WEEKDAYS_SHORT[c.weekday] }}</span>
            <span class="text-[10px] tabular-nums opacity-75">{{ c.items.length }} 部</span>
            <span
              v-if="c.weekday === data.today_weekday && selectedDay !== c.weekday"
              aria-hidden="true"
              class="absolute top-1.5 right-1.5 size-1.5 rounded-full bg-today"
            />
          </button>
        </div>

        <header class="mb-3 flex items-baseline gap-2">
          <h2 class="font-serif text-2xl font-black" :class="selectedDay === data.today_weekday && 'text-today'">
            {{ WEEKDAYS[selectedDay] }}
          </h2>
          <span v-if="selectedDay === data.today_weekday" class="text-sm text-today">今天</span>
          <span v-if="columns[selectedDay]?.latest_import_date" class="ml-auto text-xs text-muted">
            {{ formatShort(columns[selectedDay].latest_import_date!) }} 更新
          </span>
        </header>
        <div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <AnimeCard v-for="i in columns[selectedDay]?.items" :key="i.id" :item="i" @open="open" />
        </div>
        <p v-if="!columns[selectedDay]?.items.length" class="rounded-lg border border-dashed border-line py-10 text-center text-sm text-muted">
          {{ trackedOnly ? '這天沒有你追蹤的作品' : '這天沒有作品' }}
        </p>
      </div>

      <ul class="mt-6 flex flex-wrap gap-x-5 gap-y-1.5 text-xs text-muted">
        <li class="flex items-center gap-1.5"><span class="h-3.5 w-3.5 rounded-sm border-l-4 border-accent bg-accent-soft" />你追蹤的作品</li>
        <li class="flex items-center gap-1.5"><span class="h-3.5 w-3.5 rounded-sm bg-surface opacity-45 ring-1 ring-line" />淡色：沒有出現在該星期最近一次的更新</li>
        <li>超過 {{ data.hide_after_days }} 天沒更新的作品會自動隱藏，可以用搜尋找回來</li>
      </ul>
    </template>

    <AnimeDetail v-if="openId" :id="openId" @close="close" @changed="onChanged" />
    <BackToTop />
  </div>
</template>
