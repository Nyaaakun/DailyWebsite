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
    <div class="mb-4 flex flex-wrap items-center gap-3 md:mb-6">
      <h1 class="font-serif text-2xl font-semibold md:text-3xl">動畫更新</h1>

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

      <SubscribeButton kind="anime" />

      <div class="flex w-full items-center gap-3 sm:ml-auto sm:w-auto">
        <label
          v-if="!showTracked"
          class="flex shrink-0 cursor-pointer items-center gap-2 text-sm text-muted select-none"
        >
          <input v-model="trackedOnly" type="checkbox" class="size-4 accent-[var(--accent)]" />
          只看追蹤
        </label>
        <AnimeSearch class="min-w-0 flex-1" @select="open" />
      </div>
    </div>

    <template v-if="showTracked">
      <StateMessage :loading="!tracked && !trackedError" :error="trackedError" @retry="loadTracked" />
      <TrackedList v-if="tracked" :data="tracked" @open="open" />
    </template>

    <StateMessage v-if="!showTracked" :loading="loading && !data" :error="error" skeleton="grid" @retry="reload" />

    <template v-if="data && !showTracked">
      <div class="hidden gap-2 lg:grid lg:grid-cols-7">
        <div
          v-for="c in columns"
          :key="c.weekday"
          class="min-h-64 rounded-lg p-2"
          :class="c.weekday === data.today_weekday ? 'bg-surface shadow-[inset_0_3px_0_var(--today)]' : 'bg-surface-2/50'"
        >
          <div class="mb-2 px-1 py-1 text-center">
            <div class="font-serif font-semibold" :class="c.weekday === data.today_weekday && 'text-today'">
              {{ WEEKDAYS[c.weekday] }}<span v-if="c.weekday === data.today_weekday" class="ml-1 text-xs">今天</span>
            </div>
            <div class="text-[11px] text-muted">
              {{ c.latest_import_date ? `最近 ${formatShort(c.latest_import_date)}` : '—' }}
            </div>
          </div>
          <div class="space-y-1.5">
            <AnimeCard v-for="i in c.items" :key="i.id" :item="i" @open="open" />
          </div>
        </div>
      </div>

      <div class="lg:hidden">
        <div class="no-scrollbar -mx-4 mb-4 flex gap-1.5 overflow-x-auto px-4">
          <button
            v-for="c in columns"
            :key="c.weekday"
            type="button"
            class="relative min-w-11 flex-1 rounded-md py-2 text-sm transition"
            :class="selectedDay === c.weekday ? 'bg-accent font-semibold text-on-accent' : 'bg-surface text-fg border border-line'"
            @click="selectedDay = c.weekday"
          >
            {{ WEEKDAYS_SHORT[c.weekday] }}
            <span
              v-if="c.weekday === data.today_weekday && selectedDay !== c.weekday"
              class="absolute top-1 right-1.5 size-1.5 rounded-full bg-today"
            />
          </button>
        </div>
        <div class="mb-2 text-xs text-muted">
          {{ WEEKDAYS[selectedDay] }}
          <template v-if="columns[selectedDay]?.latest_import_date">
            · 最近更新 {{ formatShort(columns[selectedDay].latest_import_date!) }}
          </template>
        </div>
        <div class="grid gap-2 sm:grid-cols-2">
          <AnimeCard v-for="i in columns[selectedDay]?.items" :key="i.id" :item="i" @open="open" />
        </div>
        <StateMessage :empty="!columns[selectedDay]?.items.length" empty-text="這天沒有作品" />
      </div>

      <ul class="mt-6 space-y-1 text-xs text-muted">
        <li>藍色左框是你追蹤的作品。</li>
        <li>反灰的作品沒有出現在該星期最近一次的更新裡。</li>
        <li>超過 {{ data.hide_after_days }} 天沒更新的作品會自動隱藏，可以用搜尋找回來。</li>
      </ul>
    </template>

    <AnimeDetail v-if="openId" :id="openId" @close="close" @changed="onChanged" />
  </div>
</template>
