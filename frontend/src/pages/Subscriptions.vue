<script setup lang="ts">
import SubscribeButton from '../components/SubscribeButton.vue'
import type { SubscriptionKind } from '../api/types'

const ITEMS: { kind: SubscriptionKind; name: string; page: string; pageName: string; text: string }[] = [
  {
    kind: 'news',
    name: '每日新聞',
    page: '/news',
    pageName: '新聞',
    text: '每天新聞整理好後，國際和科技各寄一封，有完整內容、觀點分析和來源。',
  },
  {
    kind: 'anime',
    name: '追番提醒',
    page: '/anime',
    pageName: '動畫',
    text: '每天動畫更新後，寄你追蹤的作品出到第幾集和觀看平台；沒有更新也會寄一封告訴你。',
  },
  {
    kind: 'acg',
    name: 'ACG情報通知',
    page: '/acg',
    pageName: 'ACG',
    text: '你按鈴鐺追蹤的項目，在開賣、開始或多天活動最後一天的前一天提醒你。',
  },
]
</script>

<template>
  <div class="max-w-[40rem] leading-relaxed">
    <RouterLink to="/account" class="mb-4 inline-block text-sm text-muted hover:text-accent">← 返回帳號</RouterLink>
    <h1 class="font-serif text-2xl font-semibold">訂閱一覽</h1>
    <p class="mt-2 text-[15px]">這些 email 會寄到你登入用的信箱，可以在這裡或各頁上方開關，各自獨立。</p>

    <ul class="mt-6 divide-y divide-line border-y border-line">
      <li v-for="it in ITEMS" :key="it.kind" class="py-4">
        <div class="flex items-center justify-between gap-3">
          <h2 class="font-semibold">{{ it.name }}</h2>
          <SubscribeButton :kind="it.kind" />
        </div>
        <p class="mt-1 text-[15px] text-muted">{{ it.text }}</p>
        <RouterLink :to="it.page" class="mt-1 inline-block text-sm underline underline-offset-4 hover:text-accent">
          前往{{ it.pageName }}頁
        </RouterLink>
      </li>
    </ul>
  </div>
</template>
