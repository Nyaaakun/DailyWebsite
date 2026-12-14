<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api/client'
import StateMessage from '../components/StateMessage.vue'
import SubscribeButton from '../components/SubscribeButton.vue'
import { useFetch } from '../composables/useFetch'
import { formatLong } from '../utils/date'

const route = useRoute()
const page = computed(() => Math.max(1, Number(route.query.page) || 1))
const { data, loading, error } = useFetch(() => api.newsPage(page.value), page)

const categories = [
  { key: 'international', label: '國際新聞' },
  { key: 'tech', label: '科技新聞' },
] as const
</script>

<template>
  <div>
    <div class="mb-4 flex items-center justify-between gap-3 md:mb-6">
      <h1 class="font-serif text-2xl font-semibold md:text-3xl">新聞</h1>
      <SubscribeButton kind="news" />
    </div>
    <StateMessage :loading="loading" :error="error" :empty="!data?.days.length" />

    <section v-for="day in data?.days" :key="day.date" class="mb-8">
      <h2 class="sticky top-14 z-10 -mx-4 mb-3 flex items-baseline gap-3 bg-bg/90 px-4 py-2 backdrop-blur md:static md:mx-0 md:px-0">
        <span class="font-serif text-3xl leading-none font-black text-today tabular-nums">{{ Number(day.date.slice(8)) }}</span>
        <span class="text-sm text-muted">{{ formatLong(day.date) }}</span>
      </h2>
      <div class="grid gap-4 md:grid-cols-2">
        <div v-for="c in categories" :key="c.key" class="rounded-lg bg-surface p-4 md:p-5">
          <h3 class="mb-1 font-serif font-semibold text-accent">{{ c.label }}</h3>
          <ol class="divide-y divide-line">
            <li v-for="a in day[c.key]" :key="a.id">
              <RouterLink :to="`/news/${a.id}`" class="group flex gap-3 py-2.5">
                <span class="w-4 shrink-0 text-sm tabular-nums text-muted">{{ a.order }}</span>
                <span class="text-[15px] leading-snug group-hover:text-accent">{{ a.title }}</span>
              </RouterLink>
            </li>
            <li v-if="!day[c.key].length" class="py-2.5 text-sm text-muted">無資料</li>
          </ol>
        </div>
      </div>
    </section>

    <nav v-if="data && data.total_pages > 1" class="flex items-center justify-center gap-3 text-sm">
      <RouterLink
        v-if="page > 1"
        :to="{ query: { page: page - 1 } }"
        class="rounded-full border border-line px-4 py-1.5 hover:bg-surface-2"
      >較新</RouterLink>
      <span class="text-muted">{{ page }} / {{ data.total_pages }}</span>
      <RouterLink
        v-if="page < data.total_pages"
        :to="{ query: { page: page + 1 } }"
        class="rounded-full border border-line px-4 py-1.5 hover:bg-surface-2"
      >較舊</RouterLink>
    </nav>
  </div>
</template>
