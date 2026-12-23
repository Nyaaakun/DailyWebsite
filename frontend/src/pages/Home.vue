<script setup lang="ts">
import { reactive } from 'vue'
import { api } from '../api/client'
import Icon from '../components/Icon.vue'
import StateMessage from '../components/StateMessage.vue'
import { useFetch } from '../composables/useFetch'
import { featureByKey } from '../features'
import { formatLong } from '../utils/date'

const { data, loading, error } = useFetch(api.digest)

const now = new Date()
const WEEKDAY_FULL = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六']
const leaf = {
  day: now.getDate(),
  month: `${now.getMonth() + 1} 月`,
  year: now.getFullYear(),
  weekday: WEEKDAY_FULL[now.getDay()],
}

// "國際新聞 · 3 則" → title and count, so the count can sit quietly beside the title.
const split = (h: string) => {
  const [title, count = ''] = h.split(' · ')
  return { title, count }
}
const action = (f: string) => (f === 'news' ? '從第一則開始讀' : f === 'acg' ? '看全部 ACG 新品與活動' : '打開週期表')

const broken = reactive(new Set<number>())
const chevron = 'M9 6l6 6-6 6'
</script>

<template>
  <div class="grid gap-8 md:grid-cols-[minmax(0,16rem)_minmax(0,1fr)] md:items-start md:gap-10 lg:grid-cols-[minmax(0,18rem)_minmax(0,1fr)]">
    <!-- today's calendar leaf -->
    <div class="mx-auto w-full max-w-[18rem] pb-3 md:sticky md:top-24">
      <div aria-hidden="true" class="flex h-7 items-center justify-around rounded-t-md bg-[var(--binding)] px-10">
        <span class="size-2.5 rounded-full bg-bg shadow-[inset_0_1px_2px_rgb(0_0_0/0.5)]" />
        <span class="size-2.5 rounded-full bg-bg shadow-[inset_0_1px_2px_rgb(0_0_0/0.5)]" />
      </div>
      <div class="relative">
        <div aria-hidden="true" class="absolute inset-x-2 top-4 -bottom-3 -rotate-1 rounded-b-sm bg-surface-2" />
        <div aria-hidden="true" class="absolute inset-x-1 top-4 -bottom-1.5 rounded-b-sm bg-surface shadow-[0_1px_0_var(--border)]" />
        <header class="leaf relative bg-surface px-6 pt-7 pb-6 shadow-[0_1px_0_var(--border)]">
          <div class="flex items-baseline justify-between text-sm text-muted">
            <span>{{ leaf.year }}</span>
            <span>{{ leaf.month }}</span>
          </div>
          <p class="my-1 text-center font-serif text-[7.5rem] leading-none font-black text-today tabular-nums md:text-[8.5rem]">
            {{ leaf.day }}
          </p>
          <p class="border-t border-line pt-3 text-center font-serif text-2xl font-semibold tracking-[0.3em]">
            {{ leaf.weekday }}
          </p>
        </header>
      </div>
    </div>

    <div class="min-w-0">
      <h1 class="sr-only">今天</h1>
      <StateMessage
        :loading="loading"
        :error="error"
        :empty="!data?.slides.length"
        empty-text="今天的新聞和動畫還沒匯入。資料匯入後會顯示在這裡。"
      />

      <div class="space-y-5">
        <RouterLink
          v-for="(s, i) in data?.slides"
          :key="i"
          :to="s.link"
          class="group flex flex-col overflow-hidden rounded-xl bg-surface shadow-[0_1px_0_var(--border)] ring-1 ring-line transition hover:-translate-y-0.5 hover:shadow-lg hover:ring-accent sm:flex-row"
        >
          <!-- picture side; shows without a picture get the section's icon on a tinted panel -->
          <div class="relative aspect-[16/9] shrink-0 overflow-hidden bg-accent-soft sm:aspect-auto sm:w-[38%]">
            <img
              v-if="s.image_url && !broken.has(i)"
              :src="s.image_url"
              alt=""
              referrerpolicy="no-referrer"
              class="absolute inset-0 size-full object-cover transition duration-500 group-hover:scale-105"
              @error="broken.add(i)"
            />
            <div v-else class="absolute inset-0 flex items-center justify-center text-accent/70">
              <Icon :d="featureByKey(s.feature)?.icon ?? ''" :size="64" />
            </div>
            <span class="absolute top-3 left-3 flex items-center gap-1 rounded-full bg-surface/90 px-2.5 py-1 text-xs font-medium text-accent shadow-sm backdrop-blur">
              <Icon :d="featureByKey(s.feature)?.icon ?? ''" :size="14" />{{ featureByKey(s.feature)?.label }}
            </span>
          </div>

          <div class="flex min-w-0 flex-1 flex-col p-5 md:p-6">
            <p class="text-xs text-muted">{{ formatLong(s.date) }}</p>
            <h2 class="mt-1 flex items-baseline gap-2">
              <span class="font-serif text-xl font-bold md:text-2xl">{{ split(s.heading).title }}</span>
              <span class="text-sm text-muted tabular-nums">{{ split(s.heading).count }}</span>
            </h2>

            <component
              :is="s.feature === 'news' ? 'ol' : 'ul'"
              class="mt-3 mb-4 space-y-1.5 text-[15px] leading-snug"
            >
              <li v-for="(line, j) in s.lines" :key="j" class="flex gap-2.5">
                <span v-if="s.feature === 'news'" class="w-3.5 shrink-0 font-serif font-bold text-muted tabular-nums">{{ j + 1 }}</span>
                <span v-else class="mt-[0.45rem] size-1.5 shrink-0 rounded-full bg-accent" />
                <span class="min-w-0 truncate" :title="line">{{ line }}</span>
              </li>
            </component>

            <span class="mt-auto inline-flex items-center gap-1 self-start text-sm font-medium text-accent">
              {{ action(s.feature) }}<Icon :d="chevron" :size="15" class="transition-transform group-hover:translate-x-0.5" />
            </span>
          </div>
        </RouterLink>
      </div>
    </div>
  </div>
</template>
