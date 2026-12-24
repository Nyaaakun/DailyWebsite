<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import type { ArticleSummary } from '../api/types'
import BackToTop from '../components/BackToTop.vue'
import Icon from '../components/Icon.vue'
import SearchBox from '../components/SearchBox.vue'
import StateMessage from '../components/StateMessage.vue'
import SubscribeButton from '../components/SubscribeButton.vue'
import { useFetch } from '../composables/useFetch'
import { formatLong, mondayIndex } from '../utils/date'

const route = useRoute()
const router = useRouter()
const page = computed(() => Math.max(1, Number(route.query.page) || 1))
const { data, loading, error, reload } = useFetch(() => api.newsPage(page.value), page)

// A timeline of days: the date sits in a margin column like a calendar tab, the day's stories on one sheet of paper.
const categories = [
  { key: 'international', label: '國際', icon: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM3 12h18M12 3c2.5 2.7 3.5 5.7 3.5 9s-1 6.3-3.5 9c-2.5-2.7-3.5-5.7-3.5-9s1-6.3 3.5-9Z' },
  { key: 'tech', label: '科技', icon: 'M7 7h10v10H7zM10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4' },
] as const

const WEEKDAYS = ['星期一', '星期二', '星期三', '星期四', '星期五', '星期六', '星期日']
const dayOf = (iso: string) => Number(iso.slice(8))
const monthOf = (iso: string) => `${Number(iso.slice(5, 7))} 月`
const weekdayOf = (iso: string) => WEEKDAYS[mondayIndex(iso)]

// Search: what is typed goes into ?q= after a short pause, so results survive going into an article and back.
const text = ref(String(route.query.q ?? ''))
const query = computed(() => String(route.query.q ?? '').trim())
let timer: number | undefined
watch(text, (v) => {
  clearTimeout(timer)
  timer = window.setTimeout(() => router.replace({ query: v.trim() ? { q: v.trim() } : {} }), 300)
})
watch(query, (q) => { if (q !== text.value.trim()) text.value = q })

const results = ref<ArticleSummary[] | null>(null)
const searching = ref(false)
const searchError = ref<string | null>(null)
let requestId = 0
async function search() {
  const q = query.value
  if (!q) return void (results.value = null)
  const my = ++requestId
  searching.value = true
  searchError.value = null
  try {
    const r = await api.searchNews(q)
    if (my === requestId) results.value = r
  } catch (e) {
    if (my === requestId) searchError.value = e instanceof Error ? e.message : String(e)
  } finally {
    if (my === requestId) searching.value = false
  }
}
watch(query, search, { immediate: true })

// Splits a title around the search words so they can be highlighted.
function parts(title: string) {
  const needle = query.value.toLowerCase()
  const i = title.toLowerCase().indexOf(needle)
  if (!needle || i < 0) return [{ text: title, hit: false }]
  return [
    { text: title.slice(0, i), hit: false },
    { text: title.slice(i, i + needle.length), hit: true },
    { text: title.slice(i + needle.length), hit: false },
  ].filter((p) => p.text)
}
const LABEL = { international: '國際', tech: '科技' } as const

const prev = 'M15 6l-6 6 6 6'
const next = 'M9 6l6 6-6 6'
</script>

<template>
  <div class="mx-auto max-w-[56rem]">
    <div class="mb-6 flex flex-wrap items-center gap-3">
      <h1 class="font-serif text-2xl font-semibold md:text-3xl">新聞</h1>
      <SearchBox v-model="text" placeholder="搜尋新聞標題或內容…" class="order-last w-full sm:order-none sm:ml-auto sm:w-64" />
      <SubscribeButton kind="news" class="ml-auto sm:ml-0" />
    </div>

    <!-- search results replace the timeline while there is a query -->
    <template v-if="query">
      <p class="mb-3 text-sm text-muted">
        <template v-if="searching && !results">搜尋中…</template>
        <template v-else-if="results">「{{ query }}」找到 {{ results.length }} 篇<template v-if="results.length >= 30">（只列出最相關的 30 篇）</template></template>
      </p>
      <StateMessage :error="searchError" :empty="!!results && !results.length && !searching" :empty-text="`找不到「${query}」相關的新聞`" @retry="search" />
      <ul v-if="results?.length" class="divide-y divide-line rounded-lg bg-surface px-5 shadow-[0_1px_0_var(--border)] transition-opacity md:px-6" :class="searching && 'opacity-50'">
        <li v-for="a in results" :key="a.id">
          <RouterLink :to="`/news/${a.id}`" :title="a.title" class="group flex gap-4 py-4">
            <div class="min-w-0 flex-1">
              <p class="flex items-center gap-2 text-xs text-muted">
                <span class="font-medium text-accent">{{ LABEL[a.category] }}</span>{{ formatLong(a.date) }}
              </p>
              <p class="mt-1 line-clamp-2 font-serif text-[16.5px] leading-snug font-semibold transition-colors group-hover:text-accent">
                <template v-for="(p, j) in parts(a.title)" :key="j"><mark v-if="p.hit" class="rounded-sm bg-accent-soft px-0.5 text-accent">{{ p.text }}</mark><template v-else>{{ p.text }}</template></template>
              </p>
              <p class="mt-1 line-clamp-2 text-sm leading-relaxed text-muted">{{ a.summary }}</p>
            </div>
            <img
              v-if="a.image_url"
              :src="a.image_url"
              alt=""
              loading="lazy"
              referrerpolicy="no-referrer"
              class="mt-0.5 size-[4.25rem] shrink-0 rounded bg-surface-2 object-cover"
              @error="($event.target as HTMLImageElement).remove()"
            />
          </RouterLink>
        </li>
      </ul>
    </template>

    <template v-else>

    <StateMessage
      :loading="loading && !data"
      :error="error"
      :empty="!!data && !data.days.length"
      empty-text="還沒有新聞。每天新聞整理好匯入後會出現在這裡。"
      @retry="reload"
    />

    <ol class="relative transition-opacity" :class="loading && data ? 'opacity-50' : ''">
      <!-- the thread that strings the days together (wide screens) -->
      <span aria-hidden="true" class="absolute top-2 bottom-2 left-[2.75rem] hidden w-px bg-line md:block" />

      <li
        v-for="day in data?.days"
        :key="day.date"
        class="relative mb-8 md:grid md:grid-cols-[5.5rem_minmax(0,1fr)] md:gap-6"
      >
        <!-- date tab -->
        <div class="sticky top-14 z-10 -mx-4 mb-3 flex items-baseline gap-2 bg-bg/90 px-4 py-2 backdrop-blur md:static md:mx-0 md:mb-0 md:block md:bg-transparent md:p-0 md:backdrop-blur-none">
          <div class="md:sticky md:top-20 md:flex md:flex-col md:items-center md:bg-bg md:py-1">
            <span class="font-serif text-4xl leading-none font-black text-today tabular-nums md:text-5xl">{{ dayOf(day.date) }}</span>
            <span class="ml-2 text-sm text-muted md:mt-1 md:ml-0">{{ monthOf(day.date) }}</span>
            <span class="ml-1.5 text-sm text-muted md:ml-0">{{ weekdayOf(day.date) }}</span>
          </div>
        </div>

        <!-- the day's sheet -->
        <div class="rounded-lg bg-surface px-5 py-4 shadow-[0_1px_0_var(--border)] md:px-6 md:py-5">
          <div class="grid grid-cols-1 gap-x-8 md:grid-cols-2">
            <section v-for="(c, ci) in categories" :key="c.key" :class="ci === 1 && 'mt-5 md:mt-0'">
              <h2 class="flex items-center gap-1.5 border-b border-fg/80 pb-2 text-sm font-semibold tracking-wide text-accent">
                <Icon :d="c.icon" :size="16" />{{ c.label }}
              </h2>
              <ol v-if="day[c.key].length" class="divide-y divide-line">
                <li v-for="a in day[c.key]" :key="a.id">
                  <RouterLink :to="`/news/${a.id}`" :title="a.title" class="group flex gap-3 py-3.5">
                    <span class="w-4 shrink-0 pt-0.5 font-serif text-sm font-bold text-muted tabular-nums">{{ a.order }}</span>
                    <div class="min-w-0 flex-1">
                      <p class="line-clamp-2 h-[2lh] font-serif text-[16.5px] leading-snug font-semibold transition-colors group-hover:text-accent">{{ a.title }}</p>
                      <p class="mt-1 line-clamp-2 h-[2lh] text-sm leading-relaxed text-muted">{{ a.summary }}</p>
                    </div>
                    <img
                      v-if="a.image_url"
                      :src="a.image_url"
                      alt=""
                      loading="lazy"
                      referrerpolicy="no-referrer"
                      class="mt-0.5 size-[4.25rem] shrink-0 rounded bg-surface-2 object-cover"
                      @error="($event.target as HTMLImageElement).remove()"
                    />
                  </RouterLink>
                </li>
              </ol>
              <p v-else class="py-4 text-sm text-muted">這天沒有{{ c.label }}新聞</p>
            </section>
          </div>
        </div>
      </li>
    </ol>

    <nav v-if="data && data.total_pages > 1" class="mt-4 flex items-center justify-center gap-3 text-sm md:pl-[6.5rem]" aria-label="分頁">
      <RouterLink
        v-if="page > 1"
        :to="{ query: { page: page - 1 } }"
        class="inline-flex items-center gap-1 rounded-full border border-line bg-surface px-4 py-1.5 transition hover:border-accent hover:text-accent"
      ><Icon :d="prev" :size="14" />較新</RouterLink>
      <span class="text-muted tabular-nums">{{ page }} / {{ data.total_pages }}</span>
      <RouterLink
        v-if="page < data.total_pages"
        :to="{ query: { page: page + 1 } }"
        class="inline-flex items-center gap-1 rounded-full border border-line bg-surface px-4 py-1.5 transition hover:border-accent hover:text-accent"
      >較舊<Icon :d="next" :size="14" /></RouterLink>
    </nav>
    </template>
    <BackToTop />
  </div>
</template>
