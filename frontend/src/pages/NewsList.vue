<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api/client'
import type { NewsDay } from '../api/types'
import Icon from '../components/Icon.vue'
import StateMessage from '../components/StateMessage.vue'
import SubscribeButton from '../components/SubscribeButton.vue'
import { useFetch } from '../composables/useFetch'
import { formatLong, mondayIndex } from '../utils/date'

const route = useRoute()
const page = computed(() => Math.max(1, Number(route.query.page) || 1))
const { data, loading, error, reload } = useFetch(() => api.newsPage(page.value), page)

// Page 1 opens with the newest day as a full briefing; every older day folds into one row of titles.
const lead = computed(() => (page.value === 1 ? data.value?.days[0] ?? null : null))
const older = computed(() => (lead.value ? data.value?.days.slice(1) : data.value?.days) ?? [])

const categories = [
  { key: 'international', label: '國際', icon: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM3 12h18M12 3c2.5 2.7 3.5 5.7 3.5 9s-1 6.3-3.5 9c-2.5-2.7-3.5-5.7-3.5-9s1-6.3 3.5-9Z' },
  { key: 'tech', label: '科技', icon: 'M7 7h10v10H7zM10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4' },
] as const

const count = (d: NewsDay) => d.international.length + d.tech.length
const dayOf = (iso: string) => Number(iso.slice(8))
const monthOf = (iso: string) => `${iso.slice(0, 4)} 年 ${Number(iso.slice(5, 7))} 月`
const weekdayOf = (iso: string) => WEEKDAYS_FULL[mondayIndex(iso)]
const WEEKDAYS_FULL = ['星期一', '星期二', '星期三', '星期四', '星期五', '星期六', '星期日']

const chevron = 'M6 9l6 6 6-6'
const prev = 'M15 6l-6 6 6 6'
const next = 'M9 6l6 6-6 6'
</script>

<template>
  <div class="mx-auto max-w-[52rem]">
    <div class="mb-5 flex items-center justify-between gap-3">
      <h1 class="font-serif text-2xl font-semibold md:text-3xl">新聞</h1>
      <SubscribeButton kind="news" />
    </div>

    <StateMessage
      :loading="loading && !data"
      :error="error"
      :empty="!!data && !data.days.length"
      empty-text="還沒有新聞。每天新聞整理好匯入後會出現在這裡。"
      @retry="reload"
    />

    <div class="transition-opacity" :class="loading && data ? 'opacity-50' : ''">
      <!-- Newest day -->
      <section v-if="lead" class="mb-10">
        <header class="mb-6 flex flex-wrap items-end gap-x-5 gap-y-3 border-b-2 border-fg pb-4">
          <div class="flex items-end gap-3">
            <span class="font-serif text-7xl leading-[0.8] font-black text-today tabular-nums">{{ dayOf(lead.date) }}</span>
            <div class="pb-0.5">
              <p class="text-sm text-muted">{{ monthOf(lead.date) }}</p>
              <p class="font-serif text-lg font-semibold">{{ weekdayOf(lead.date) }}</p>
            </div>
          </div>
          <span class="ml-auto pb-0.5 text-sm text-muted">{{ count(lead) }} 篇</span>
        </header>

        <div class="grid gap-8 md:grid-cols-2">
          <div v-for="c in categories" :key="c.key">
            <h2 class="mb-3 flex items-center gap-2 font-serif text-lg font-semibold">
              <span class="grid size-8 place-items-center rounded-full bg-accent-soft text-accent"><Icon :d="c.icon" :size="17" /></span>
              {{ c.label }}
            </h2>
            <ol v-if="lead[c.key].length" class="space-y-3">
              <li v-for="a in lead[c.key]" :key="a.id">
                <RouterLink
                  :to="`/news/${a.id}`"
                  class="group flex gap-3 rounded-lg bg-surface p-3.5 shadow-[0_1px_0_var(--border)] transition hover:ring-1 hover:ring-accent"
                >
                  <span class="w-6 shrink-0 font-serif text-2xl leading-none font-black text-accent/40 tabular-nums">{{ a.order }}</span>
                  <div class="min-w-0 flex-1">
                    <p class="font-serif text-[17px] leading-snug font-semibold group-hover:text-accent">{{ a.title }}</p>
                    <p v-if="a.summary" class="mt-1 line-clamp-2 text-sm leading-relaxed text-muted">{{ a.summary }}</p>
                  </div>
                  <img
                    v-if="a.image_url"
                    :src="a.image_url"
                    alt=""
                    loading="lazy"
                    referrerpolicy="no-referrer"
                    class="size-16 shrink-0 rounded-md bg-surface-2 object-cover sm:size-20"
                    @error="($event.target as HTMLImageElement).remove()"
                  />
                </RouterLink>
              </li>
            </ol>
            <p v-else class="rounded-lg border border-dashed border-line py-6 text-center text-sm text-muted">這天沒有{{ c.label }}新聞</p>
          </div>
        </div>
      </section>

      <!-- Earlier days -->
      <section v-if="older.length">
        <h2 v-if="lead" class="mb-2 text-sm font-semibold text-muted">之前的新聞</h2>
        <ul class="divide-y divide-line border-y border-line">
          <li v-for="d in older" :key="d.date">
            <details class="group">
              <summary class="flex cursor-pointer list-none items-center gap-3 py-3 [&::-webkit-details-marker]:hidden">
                <span class="w-9 text-center font-serif text-2xl leading-none font-black text-today/80 tabular-nums">{{ dayOf(d.date) }}</span>
                <span class="flex-1 text-[15px]">{{ formatLong(d.date) }}</span>
                <span class="text-sm text-muted">{{ count(d) }} 篇</span>
                <Icon :d="chevron" :size="16" class="text-muted transition group-open:rotate-180" />
              </summary>
              <div class="grid gap-x-8 gap-y-4 pb-5 pl-12 md:grid-cols-2">
                <div v-for="c in categories" :key="c.key">
                  <p class="mb-1 flex items-center gap-1.5 text-sm font-semibold text-accent"><Icon :d="c.icon" :size="15" />{{ c.label }}</p>
                  <ol>
                    <li v-for="a in d[c.key]" :key="a.id">
                      <RouterLink :to="`/news/${a.id}`" class="group/a flex gap-2 py-1.5">
                        <span class="w-4 shrink-0 text-sm text-muted tabular-nums">{{ a.order }}</span>
                        <span class="text-[15px] leading-snug group-hover/a:text-accent">{{ a.title }}</span>
                      </RouterLink>
                    </li>
                    <li v-if="!d[c.key].length" class="py-1.5 text-sm text-muted">無</li>
                  </ol>
                </div>
              </div>
            </details>
          </li>
        </ul>
      </section>
    </div>

    <nav v-if="data && data.total_pages > 1" class="mt-8 flex items-center justify-center gap-3 text-sm" aria-label="分頁">
      <RouterLink
        v-if="page > 1"
        :to="{ query: { page: page - 1 } }"
        class="inline-flex items-center gap-1 rounded-full border border-line px-4 py-1.5 transition hover:border-accent hover:text-accent"
      ><Icon :d="prev" :size="14" />較新</RouterLink>
      <span class="text-muted tabular-nums">{{ page }} / {{ data.total_pages }}</span>
      <RouterLink
        v-if="page < data.total_pages"
        :to="{ query: { page: page + 1 } }"
        class="inline-flex items-center gap-1 rounded-full border border-line px-4 py-1.5 transition hover:border-accent hover:text-accent"
      >較舊<Icon :d="next" :size="14" /></RouterLink>
    </nav>
  </div>
</template>
