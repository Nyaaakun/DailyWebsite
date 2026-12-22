<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import AccountSheet from '../components/AccountSheet.vue'
import { forgetUser, user } from '../composables/useAuth'
import { close as closePlayer } from '../composables/useSpeech'
import { accountIcons } from '../features'

const router = useRouter()

// Deleting needs the word typed out, so it can't happen from a stray tap.
const WORD = '刪除'
const LOST = ['帳號和登入紀錄', '動畫的追蹤和評分', 'ACG 的追蹤', 'email 訂閱和寄信紀錄']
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
  <AccountSheet v-if="user" title="刪除帳號" :icon="accountIcons.delete" danger>
    <p v-if="user.is_admin" class="text-[15px] text-muted">管理者帳號不能在這裡刪除。</p>
    <template v-else>
      <p class="text-[15px]">以下資料會立即永久刪除，<strong class="text-today">無法復原</strong>：</p>
      <ul class="mt-3 grid gap-2 sm:grid-cols-2">
        <li
          v-for="t in LOST"
          :key="t"
          class="rounded-md border border-line px-3 py-2 text-[15px] text-muted line-through decoration-today/60"
        >{{ t }}</li>
      </ul>
      <p class="mt-4 text-[15px] text-muted">你的帳號也會從允許名單移除，之後想再使用要重新送出申請。</p>

      <form class="mt-6 rounded-lg bg-today-soft p-4" @submit.prevent="ready && deleteAccount()">
        <label for="confirm-delete" class="text-sm">請輸入「<strong>{{ WORD }}</strong>」確認</label>
        <div class="mt-2 flex gap-2">
          <input
            id="confirm-delete"
            v-model="typed"
            autocomplete="off"
            class="min-w-0 flex-1 rounded-md border border-line bg-surface px-3 py-2 outline-none focus:border-today"
          />
          <button
            type="submit"
            :disabled="!ready || busy"
            class="shrink-0 rounded-full bg-today px-4 py-1.5 text-sm font-medium text-white transition disabled:opacity-40"
          >{{ busy ? '刪除中…' : '永久刪除' }}</button>
        </div>
        <p v-if="error" role="alert" class="mt-2 text-sm text-today">{{ error }}</p>
      </form>
    </template>
  </AccountSheet>
</template>
