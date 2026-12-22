<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api/client'
import Icon from '../components/Icon.vue'
import StateMessage from '../components/StateMessage.vue'
import SubscribeButton from '../components/SubscribeButton.vue'
import { useFetch } from '../composables/useFetch'
import { formatLong } from '../utils/date'

const route = useRoute()
const page = computed(() => Math.max(1, Number(route.query.page) || 1))
const { data, loading, error, reload } = useFetch(() => api.newsPage(page.value), page)

// Each day reads like a newspaper page: per category the first story leads with its summary, the rest are a numbered list.
const categories = [
  { key: 'international', label: '國際', icon: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM3 12h18M12 3c2.5 2.7 3.5 5.7 3.5 9s-1 6.3-3.5 9c-2.5-2.7-3.5-5.7-3.5-9s1-6.3 3.5-9Z' },
  { key: 'tech', label: '科技', icon: 'M7 7h10v10H7zM10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4' },
] as const
const prev = 'M15 6l-6 6 6 6'
const next = 'M9 6l6 6-6 6'
</script>

<template>
  <div>
    <div class="mb-4 flex items-center justify-between gap-3 md:mb-6">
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
      <section v-for="day in data?.days" :key="day.date" class="mb-10">
        <h2 class="sticky top-14 z-10 -mx-4 mb-4 flex items-baseline gap-3 border-b-2 border-fg bg-bg/90 px-4 py-2 backdrop-blur md:static md:mx-0 md:px-0">
          <span class="font-serif text-4xl leading-none font-black text-today tabular-nums">{{ Number(day.date.slice(8)) }}</span>
          <span class="text-sm text-muted">{{ formatLong(day.date) }}</span>
        </h2>

        <div class="grid gap-x-8 gap-y-6 md:grid-cols-2 md:divide-x md:divide-line">
          <article v-for="(c, ci) in categories" :key="c.key" :class="ci === 1 && 'md:pl-8'">
            <h3 class="mb-3 flex items-center gap-1.5 text-sm font-semibold text-accent">
              <Icon :d="c.icon" :size="16" />{{ c.label }}
            </h3>

            <template v-if="day[c.key].length">
              <RouterLink :to="`/news/${day[c.key][0].id}`" class="group block rounded-lg bg-surface p-4 shadow-[0_1px_0_var(--border)]">
                <img
                  v-if="day[c.key][0].image_url"
                  :src="day[c.key][0].image_url!"
                  alt=""
                  loading="lazy"
                  referrerpolicy="no-referrer"
                  class="mb-3 aspect-[16/9] w-full rounded-md bg-surface-2 object-cover"
                  @error="($event.target as HTMLImageElement).remove()"
                />
                <p class="font-serif text-xl leading-snug font-semibold group-hover:text-accent">{{ day[c.key][0].title }}</p>
                <p v-if="day[c.key][0].summary" class="mt-2 line-clamp-3 text-[15px] leading-relaxed text-muted">
                  {{ day[c.key][0].summary }}
                </p>
              </RouterLink>
              <ol class="mt-2 divide-y divide-line">
                <li v-for="a in day[c.key].slice(1)" :key="a.id">
                  <RouterLink :to="`/news/${a.id}`" class="group flex gap-3 py-2.5">
                    <span class="w-5 shrink-0 pt-0.5 font-serif text-sm font-semibold text-muted tabular-nums">{{ a.order }}</span>
                    <span class="text-[15px] leading-snug group-hover:text-accent">{{ a.title }}</span>
                  </RouterLink>
                </li>
              </ol>
            </template>
            <p v-else class="rounded-lg border border-dashed border-line py-6 text-center text-sm text-muted">這天沒有{{ c.label }}新聞</p>
          </article>
        </div>
      </section>
    </div>

    <nav v-if="data && data.total_pages > 1" class="flex items-center justify-center gap-3 text-sm" aria-label="分頁">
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
