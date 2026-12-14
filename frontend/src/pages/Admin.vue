<script setup lang="ts">
import { ref } from 'vue'
import { api } from '../api/client'
import type { AllowedEmail } from '../api/types'
import StateMessage from '../components/StateMessage.vue'
import { user } from '../composables/useAuth'
import { useFetch } from '../composables/useFetch'

const SUBSCRIPTION_LABELS = { news: '新聞', anime: '動畫' } as const

const { data, loading, error } = useFetch(api.allowedEmails)

const email = ref('')
const busy = ref(false)
const message = ref<{ ok: boolean; text: string } | null>(null)

async function run(action: () => Promise<AllowedEmail[]>, done: string) {
  busy.value = true
  message.value = null
  try {
    data.value = await action()
    message.value = { ok: true, text: done }
    return true
  } catch (e) {
    message.value = { ok: false, text: e instanceof Error ? e.message : String(e) }
    return false
  } finally {
    busy.value = false
  }
}

async function add() {
  const value = email.value.trim().toLowerCase()
  if (!value) return
  if (await run(() => api.addAllowedEmail(value), `已加入 ${value}。`)) email.value = ''
}

async function remove(row: AllowedEmail) {
  if (!confirm(`要移除 ${row.email} 嗎？對方會立刻被登出，之後也無法再登入。追蹤和評分資料會保留。`)) return
  await run(() => api.removeAllowedEmail(row.email), `已移除 ${row.email}。`)
}

function formatTime(iso: string | null) {
  if (!iso) return null
  return new Date(iso.endsWith('Z') || iso.includes('+') ? iso : iso + 'Z').toLocaleString('zh-TW', {
    year: 'numeric',
    month: 'numeric',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}
</script>

<template>
  <div class="max-w-[42rem]">
    <h1 class="mb-6 font-serif text-2xl font-semibold md:text-3xl">管理</h1>

    <section class="rounded-lg bg-surface p-5 md:p-6">
      <h2 class="font-serif text-lg font-semibold">允許登入的帳號</h2>
      <p class="mt-1 text-sm leading-relaxed text-muted">
        加入後對方就能用這個 Google 帳號登入。Google 登入設定還在「測試中」的話，也要把同一個 email 加進 Google Cloud Console 的測試使用者。
      </p>

      <form class="mt-4 flex gap-2" @submit.prevent="add">
        <label for="new-email" class="sr-only">要加入的 email</label>
        <input
          id="new-email"
          v-model="email"
          type="email"
          required
          autocomplete="off"
          placeholder="name@example.com"
          class="min-w-0 flex-1 rounded-full border border-line bg-bg px-4 py-2 text-[15px] outline-none focus:border-accent"
        />
        <button
          type="submit"
          :disabled="busy || !email.trim()"
          class="shrink-0 rounded-full bg-accent px-5 py-2 text-sm font-medium text-on-accent transition disabled:opacity-50"
        >
          加入
        </button>
      </form>

      <p
        v-if="message"
        role="status"
        class="mt-3 rounded-md px-4 py-2.5 text-sm"
        :class="message.ok ? 'bg-accent-soft text-accent' : 'bg-today-soft text-today'"
      >
        {{ message.text }}
      </p>

      <StateMessage :loading="loading" :error="error" :empty="!data?.length" empty-text="名單是空的。" />

      <ul v-if="data?.length" class="mt-4 divide-y divide-line">
        <li v-for="row in data" :key="row.email" class="flex items-center gap-3 py-3">
          <div class="min-w-0 flex-1">
            <p class="truncate text-[15px]">
              {{ row.email }}
              <span v-if="row.email === user?.email" class="ml-1 text-xs text-accent">（你）</span>
            </p>
            <p class="mt-0.5 text-xs text-muted">
              <template v-if="row.last_login_at">{{ row.name }}，最後登入 {{ formatTime(row.last_login_at) }}</template>
              <template v-else>還沒登入過</template>
            </p>
            <p class="mt-1.5 flex flex-wrap items-center gap-1.5 text-xs">
              <span class="text-muted">訂閱：</span>
              <span
                v-for="k in row.subscriptions"
                :key="k"
                class="rounded-full bg-accent-soft px-2 py-0.5 text-accent"
              >{{ SUBSCRIPTION_LABELS[k] }}</span>
              <span v-if="!row.subscriptions.length" class="text-muted">無</span>
            </p>
          </div>
          <span
            v-if="row.source === 'admin'"
            class="shrink-0 rounded-full border border-line px-2.5 py-0.5 text-xs text-muted"
            title="管理者一定可以登入，不能從名單移除"
          >管理者</span>
          <button
            v-else
            type="button"
            :disabled="busy"
            class="shrink-0 rounded-full px-3 py-1 text-sm text-today transition hover:bg-today-soft disabled:opacity-50"
            @click="remove(row)"
          >
            移除
          </button>
        </li>
      </ul>
    </section>
  </div>
</template>
