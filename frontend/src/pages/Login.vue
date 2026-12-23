<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import Icon from '../components/Icon.vue'
import Leaf from '../components/Leaf.vue'
import LogoMark from '../components/LogoMark.vue'
import { loginUrl } from '../composables/useAuth'
import { features } from '../features'

const route = useRoute()

const ERRORS: Record<string, string> = {
  forbidden: '這個 Google 帳號沒有使用權限，也無法送出申請。請換一個帳號，或直接聯絡網站管理者。',
  cancelled: '登入已取消。',
  state: '登入連結已失效，請再按一次登入。',
  google: 'Google 驗證沒有成功，請再試一次。',
  config: '網站還沒設定 Google 登入，請管理者設定 GOOGLE_CLIENT_ID 與 GOOGLE_CLIENT_SECRET。',
}

const pending = computed(() => route.query.error === 'pending')
const deleted = computed(() => route.query.deleted === '1')
const error = computed(() => ERRORS[String(route.query.error ?? '')] ?? null)
const href = computed(() => {
  const next = typeof route.query.next === 'string' ? route.query.next : '/'
  return loginUrl(next)
})

// The login card is today's sheet of the desk calendar, like the home page.
const now = new Date()
const WEEKDAYS = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六']
const today = { year: now.getFullYear(), month: `${now.getMonth() + 1} 月`, day: now.getDate(), weekday: WEEKDAYS[now.getDay()] }
</script>

<template>
  <div class="mx-auto mt-[6vh] max-w-sm pb-6">
    <Leaf>
      <section class="px-7 pt-6 pb-8">
        <div class="flex items-baseline justify-between text-sm text-muted">
          <span>{{ today.year }}</span>
          <span>{{ today.month }}</span>
        </div>
        <p class="text-center font-serif text-[6.5rem] leading-none font-black text-today tabular-nums">{{ today.day }}</p>
        <p class="mt-1 border-b border-line pb-4 text-center font-serif text-xl font-semibold tracking-[0.3em]">
          {{ today.weekday }}
        </p>

        <div class="mt-6 flex items-center justify-center gap-3">
          <LogoMark :size="40" />
          <h1 class="font-serif text-3xl font-black">Daily</h1>
        </div>
        <ul class="mt-4 flex justify-center gap-6 text-sm text-muted">
          <li v-for="f in features" :key="f.key" class="flex flex-col items-center gap-1">
            <span class="grid size-10 place-items-center rounded-full bg-accent-soft text-accent">
              <Icon :d="f.icon" :size="20" />
            </span>
            {{ f.label }}
          </li>
        </ul>

        <div v-if="pending" role="status" class="mt-6 rounded-md bg-accent-soft px-4 py-3 text-sm leading-relaxed">
          <p class="font-semibold text-accent">申請中</p>
          <p class="mt-1">已送出使用申請。管理者核准後，會寄信到你的 Google 信箱通知你，之後就能用同一個帳號登入。</p>
        </div>
        <div v-if="deleted" role="status" class="mt-6 rounded-md bg-accent-soft px-4 py-3 text-sm leading-relaxed">
          <p class="font-semibold text-accent">帳號已刪除</p>
          <p class="mt-1">你的帳號和所有相關資料都已刪除。之後想再使用，用 Google 登入會重新送出申請。</p>
        </div>
        <p v-if="error" role="alert" class="mt-6 rounded-md bg-today-soft px-4 py-3 text-sm leading-relaxed text-today">
          {{ error }}
        </p>

        <a
          :href="href"
          class="mt-7 flex items-center justify-center gap-3 rounded-full border border-line bg-surface px-5 py-3 font-medium shadow-[0_1px_0_var(--border)] transition hover:border-accent hover:bg-accent-soft/50 focus-visible:border-accent focus-visible:outline-none"
        >
          <svg aria-hidden="true" viewBox="0 0 48 48" class="size-5">
            <path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z" />
            <path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z" />
            <path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z" />
            <path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z" />
          </svg>
          使用 Google 帳號登入
        </a>
        <p class="mt-4 text-center text-xs leading-relaxed text-muted">登入後會一直保持登入，你的追蹤只有你看得到，評分只會以所有人的平均顯示。</p>
      </section>
    </Leaf>
  </div>
</template>
