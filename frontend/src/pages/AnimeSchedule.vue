<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import type { Tracked } from '../api/types'
import AnimeCard from '../components/AnimeCard.vue'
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

const showTracked = computed(() => route.query.view === 'tracked')
const setView = (tracked: boolean) =>
  router.replace({ query: { ...route.query, view: tracked ? 'tracked' : undefined } })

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

function onChanged() {
  reload()
  if (showTracked.value) loadTracked()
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
      <h1 class="font-serif text-2xl font-semibold md:text-3xl">動畫</h1>

      <div class="flex rounded-full border border-line bg-surface p-0.5 text-sm" role="tablist">
        <button
          type="button"
          role="tab"
          :aria-selected="!showTracked"
          class="rounded-full px-3.5 py-1 transition"
          :class="!showTracked ? 'bg-accent font-medium text-on-accent' : 'text-muted hover:text-fg'"
          @click="setView(false)"
        >週期表</button>
        <button
          type="button"
          role="tab"
          :aria-selected="showTracked"
          class="rounded-full px-3.5 py-1 transition"
          :class="showTracked ? 'bg-accent font-medium text-on-accent' : 'text-muted hover:text-fg'"
          @click="setView(true)"
        >追蹤清單<span v-if="tracked" class="ml-1 text-xs opacity-80">{{ tracked.total }}</span></button>
      </div>

      <SubscribeButton kind="anime" class="sm:ml-auto" />

      <div class="flex w-full items-center gap-2">
        <AnimeSearch class="min-w-0 flex-1" @select="open" />
        <button
          v-if="!showTracked"
          type="button"
          :aria-pressed="trackedOnly"
          class="shrink-0 rounded-full border px-3.5 py-1.5 text-sm transition"
          :class="trackedOnly ? 'border-accent bg-accent-soft text-accent' : 'border-line bg-surface text-muted hover:text-fg'"
          @click="trackedOnly = !trackedOnly"
        >只看追蹤</button>
      </div>
    </div>

    <template v-if="showTracked">
      <StateMessage :loading="!tracked && !trackedError" :error="trackedError" @retry="loadTracked" />
      <TrackedList v-if="tracked" :data="tracked" @open="open" />
    </template>

    <StateMessage v-if="!showTracked" :loading="loading && !data" :error="error" skeleton="grid" @retry="reload" />

    <template v-if="data && !showTracked">
      <!-- Wide screens: the whole week on one sheet, one column per weekday. -->
      <div class="hidden overflow-hidden rounded-lg bg-surface shadow-[0_1px_0_var(--border)] lg:grid lg:grid-cols-7 lg:divide-x lg:divide-line">
        <section
          v-for="c in columns"
          :key="c.weekday"
          class="min-h-72 min-w-0"
          :class="c.weekday === data.today_weekday && 'bg-today-soft/40'"
        >
          <header
            class="border-b-2 px-2 pt-3 pb-2 text-center"
            :class="c.weekday === data.today_weekday ? 'border-today' : 'border-fg/80'"
          >
            <p class="font-serif text-lg font-black" :class="c.weekday === data.today_weekday && 'text-today'">
              {{ WEEKDAYS[c.weekday] }}
            </p>
            <p class="text-[11px] text-muted">
              <template v-if="c.weekday === data.today_weekday">今天</template>
              <template v-else-if="c.latest_import_date">{{ formatShort(c.latest_import_date) }} 更新</template>
              <template v-else>&nbsp;</template>
            </p>
          </header>
          <div class="space-y-0.5 p-1.5">
            <AnimeCard v-for="i in c.items" :key="i.id" :item="i" @open="open" />
            <p v-if="!c.items.length" class="py-6 text-center text-xs text-muted">沒有作品</p>
          </div>
        </section>
      </div>

      <!-- Phones and tablets: pick a weekday, then one list. -->
      <div class="lg:hidden">
        <div class="mb-3 grid grid-cols-7 gap-1" role="tablist" aria-label="星期">
          <button
            v-for="c in columns"
            :key="c.weekday"
            type="button"
            role="tab"
            :aria-selected="selectedDay === c.weekday"
            class="relative flex flex-col items-center rounded-t-md border-b-2 pt-1.5 pb-1 transition"
            :class="selectedDay === c.weekday
              ? (c.weekday === data.today_weekday ? 'border-today bg-surface text-today' : 'border-accent bg-surface text-accent')
              : 'border-transparent text-muted hover:text-fg'"
            @click="selectedDay = c.weekday"
          >
            <span class="font-serif text-lg leading-tight font-black">{{ WEEKDAYS_SHORT[c.weekday] }}</span>
            <span class="text-[10px] tabular-nums">{{ c.items.length }}</span>
            <span
              v-if="c.weekday === data.today_weekday"
              aria-hidden="true"
              class="absolute top-1 right-1.5 size-1.5 rounded-full bg-today"
            />
          </button>
        </div>

        <section class="rounded-lg bg-surface px-2 py-3 shadow-[0_1px_0_var(--border)]">
          <header class="mx-1.5 mb-1 flex items-baseline gap-2 border-b border-fg/80 pb-2">
            <h2 class="font-serif text-lg font-black" :class="selectedDay === data.today_weekday && 'text-today'">
              {{ WEEKDAYS[selectedDay] }}
            </h2>
            <span v-if="selectedDay === data.today_weekday" class="text-xs text-today">今天</span>
            <span v-if="columns[selectedDay]?.latest_import_date" class="ml-auto text-xs text-muted">
              {{ formatShort(columns[selectedDay].latest_import_date!) }} 更新
            </span>
          </header>
          <div class="grid gap-x-3 gap-y-0.5 sm:grid-cols-2">
            <AnimeCard v-for="i in columns[selectedDay]?.items" :key="i.id" :item="i" @open="open" />
          </div>
          <p v-if="!columns[selectedDay]?.items.length" class="py-8 text-center text-sm text-muted">
            {{ trackedOnly ? '這天沒有你追蹤的作品' : '這天沒有作品' }}
          </p>
        </section>
      </div>

      <ul class="mt-5 flex flex-wrap gap-x-5 gap-y-1.5 text-xs text-muted">
        <li class="flex items-center gap-1.5"><span class="h-3.5 w-[3px] rounded-full bg-accent" />你追蹤的作品</li>
        <li class="flex items-center gap-1.5"><span class="opacity-45">淡色</span>沒有出現在該星期最近一次的更新</li>
        <li>超過 {{ data.hide_after_days }} 天沒更新的作品會自動隱藏，可以用搜尋找回來</li>
      </ul>
    </template>

    <AnimeDetail v-if="openId" :id="openId" @close="close" @changed="onChanged" />
  </div>
</template>
