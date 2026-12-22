<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { forgetUser, user } from '../composables/useAuth'
import { close as closePlayer } from '../composables/useSpeech'

const router = useRouter()

// Deleting needs the word typed out, so it can't happen from a stray tap.
const WORD = '刪除'
const typed = ref('')
const busy = ref(false)
const error = ref<string | null>(null)
const ready = computed(() => typed.value.trim() === WORD)

async function deleteAccount() {
  busy.value = true
  error.value = null
  try {
    const res = await fetch('/api/auth/account', {
      method: 'DELETE',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ confirm: typed.value.trim() }),
    })
    if (!res.ok) {
      const body = await res.json().catch(() => null)
      throw new Error(typeof body?.detail === 'string' ? body.detail : `${res.status} ${res.statusText}`)
    }
    closePlayer()
    forgetUser()
    router.replace({ path: '/login', query: { deleted: '1' } })
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div v-if="user" class="max-w-[40rem] leading-relaxed">
    <RouterLink to="/account" class="mb-4 inline-block text-sm text-muted hover:text-accent">← 返回帳號</RouterLink>
    <h1 class="font-serif text-2xl font-semibold">刪除帳號</h1>

    <p v-if="user.is_admin" class="mt-3 text-[15px] text-muted">管理者帳號不能在這裡刪除。</p>
    <template v-else>
      <p class="mt-3 text-[15px]">會永久刪除：</p>
      <ul class="mt-1 list-disc space-y-1 pl-5 text-[15px]">
        <li>你的帳號和登入紀錄</li>
        <li>動畫的追蹤和評分</li>
        <li>ACG 的追蹤</li>
        <li>email 訂閱和寄信紀錄</li>
      </ul>
      <p class="mt-3 text-[15px]">
        <strong>刪除後無法復原。</strong>你的帳號也會從允許名單移除，之後想再使用要重新送出申請。
      </p>

      <form class="mt-6 rounded-lg border border-today bg-today-soft p-4" @submit.prevent="ready && deleteAccount()">
        <label for="confirm-delete" class="text-sm">請輸入「{{ WORD }}」確認：</label>
        <input
          id="confirm-delete"
          v-model="typed"
          autocomplete="off"
          class="mt-2 block w-full rounded-md border border-line bg-surface px-3 py-2 outline-none focus:border-today"
        />
        <p v-if="error" role="alert" class="mt-2 text-sm text-today">{{ error }}</p>
        <button
          type="submit"
          :disabled="!ready || busy"
          class="mt-3 rounded-full bg-today px-4 py-1.5 text-sm font-medium text-white transition disabled:opacity-40"
        >{{ busy ? '刪除中…' : '永久刪除' }}</button>
      </form>
    </template>
  </div>
</template>
