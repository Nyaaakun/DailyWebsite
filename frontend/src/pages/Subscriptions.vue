<script setup lang="ts">
import AccountSheet from '../components/AccountSheet.vue'
import Icon from '../components/Icon.vue'
import SubscribeButton from '../components/SubscribeButton.vue'
import type { SubscriptionKind } from '../api/types'
import { accountIcons, featureByKey } from '../features'

const ITEMS: { kind: SubscriptionKind; name: string; text: string }[] = [
  { kind: 'news', name: '每日新聞', text: '每天新聞整理好後，國際和科技各寄一封，有完整內容、觀點分析和來源。' },
  { kind: 'anime', name: '追番提醒', text: '每天動畫更新後，寄你追蹤的作品出到第幾集和觀看平台；沒有更新也會寄一封告訴你。' },
  { kind: 'acg', name: 'ACG情報通知', text: '你按鈴鐺追蹤的項目，在開賣、開始或多天活動最後一天的前一天提醒你。' },
]
</script>

<template>
  <AccountSheet title="訂閱一覽" :icon="accountIcons.subscriptions">
    <p class="text-[15px] text-muted">寄到你登入用的信箱。也可以在各頁上方開關，各自獨立。</p>

    <ul class="mt-5 space-y-3">
      <li v-for="it in ITEMS" :key="it.kind" class="rounded-lg border border-line p-4">
        <div class="flex items-center gap-3">
          <Icon :d="featureByKey(it.kind)?.icon ?? ''" :size="20" class="shrink-0 text-accent" />
          <h2 class="min-w-0 flex-1 font-semibold">{{ it.name }}</h2>
          <SubscribeButton :kind="it.kind" />
        </div>
        <p class="mt-2 text-[15px] text-muted">{{ it.text }}</p>
        <RouterLink
          :to="featureByKey(it.kind)?.path ?? '/'"
          class="mt-2 inline-block text-sm text-accent underline-offset-4 hover:underline"
        >前往{{ featureByKey(it.kind)?.label }}頁</RouterLink>
      </li>
    </ul>
  </AccountSheet>
</template>
