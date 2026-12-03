<script setup lang="ts">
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
</script>

<template>
  <div class="grid gap-6 md:grid-cols-[minmax(0,17rem)_minmax(0,1fr)] md:items-start md:gap-10">
    <header class="leaf bg-surface px-6 pt-8 pb-6 shadow-[0_1px_0_var(--border)] md:sticky md:top-24">
      <div class="flex items-baseline justify-between text-sm text-muted">
        <span>{{ leaf.year }}</span>
        <span>{{ leaf.month }}</span>
      </div>
      <p class="my-1 text-center font-serif text-[7.5rem] leading-none font-black text-today tabular-nums md:text-[9rem]">
        {{ leaf.day }}
      </p>
      <p class="border-t border-line pt-3 text-center font-serif text-2xl font-semibold tracking-[0.3em]">
        {{ leaf.weekday }}
      </p>
    </header>

    <div class="max-w-[42rem]">
      <StateMessage
        :loading="loading"
        :error="error"
        :empty="!data?.slides.length"
        empty-text="今天的新聞和動畫還沒匯入。資料匯入後會顯示在這裡。"
      />

      <section
        v-for="(s, i) in data?.slides"
        :key="i"
        class="border-b border-line py-6 first:pt-0 last:border-b-0"
      >
        <div class="mb-3 flex items-center gap-2 text-sm text-muted">
          <Icon :d="featureByKey(s.feature)?.icon ?? ''" :size="18" class="text-accent" />
          <span>{{ formatLong(s.date) }}</span>
        </div>
        <h2 class="mb-3 font-serif text-xl font-semibold md:text-2xl">{{ s.heading }}</h2>
        <img
          v-if="s.image_url"
          :src="s.image_url"
          alt=""
          class="mb-4 aspect-[16/7] w-full rounded-lg object-cover"
        />
        <component
          :is="s.feature === 'news' ? 'ol' : 'ul'"
          class="mb-4 space-y-2 text-[15px] leading-snug"
        >
          <li v-for="(line, j) in s.lines" :key="j" class="flex gap-3">
            <span v-if="s.feature === 'news'" class="w-4 shrink-0 text-right text-muted tabular-nums">{{ j + 1 }}</span>
            <span v-else class="mt-2 size-1.5 shrink-0 rounded-full bg-accent" />
            <span class="min-w-0">{{ line }}</span>
          </li>
        </component>
        <RouterLink
          :to="s.link"
          class="inline-flex rounded-full bg-accent-soft px-4 py-1.5 text-sm font-medium text-accent hover:bg-accent hover:text-on-accent"
        >{{ s.feature === 'news' ? '從第一則開始讀' : '打開週期表' }}</RouterLink>
      </section>
    </div>
  </div>
</template>
