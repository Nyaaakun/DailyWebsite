<script setup lang="ts">
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import AccountSheet from '../components/AccountSheet.vue'
import Icon from '../components/Icon.vue'
import { accountIcons } from '../features'

// Feedback is mailed to the site owner. The page the user came from (passed by the account page) helps locate the problem.
const route = useRoute()
const from = typeof route.query.from === 'string' ? route.query.from.slice(0, 200) : ''

const CATEGORIES = [
  { key: 'bug', label: '問題' },
  { key: 'idea', label: '建議' },
  { key: 'other', label: '其他' },
] as const
const MAX = 2000
const category = ref<'bug' | 'idea' | 'other'>('bug')
const message = ref('')
const sending = ref(false)
const sent = ref(false)
const error = ref<string | null>(null)
const check = 'M5 12.5 10 17l9-10'

async function send() {
  sending.value = true
  error.value = null
  try {
    const res = await fetch('/api/feedback', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ category: category.value, message: message.value.trim(), page: from }),
    })
    if (!res.ok) {
      const body = await res.json().catch(() => null)
      throw new Error(typeof body?.detail === 'string' ? body.detail : `${res.status} ${res.statusText}`)
    }
    sent.value = true
    message.value = ''
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <AccountSheet title="回報問題" :icon="accountIcons.feedback">
    <div v-if="sent" role="status" class="flex flex-col items-center py-6 text-center">
      <span class="grid size-14 place-items-center rounded-full bg-accent-soft text-accent">
        <Icon :d="check" :size="28" />
      </span>
      <p class="mt-4 font-serif text-xl font-semibold">已送出，謝謝你的回報</p>
      <button
        type="button"
        class="mt-4 rounded-full border border-line px-4 py-1 text-sm text-muted transition hover:border-accent hover:text-accent"
        @click="sent = false"
      >再寫一則</button>
    </div>

    <form v-else @submit.prevent="message.trim() && send()">
      <p class="text-[15px] text-muted">遇到問題或有想要的功能，寫在這裡會寄給網站管理者。</p>

      <div class="mt-5 flex gap-2 text-sm" role="radiogroup" aria-label="類型">
        <button
          v-for="c in CATEGORIES"
          :key="c.key"
          type="button"
          role="radio"
          :aria-checked="category === c.key"
          class="rounded-full border px-4 py-1 transition"
          :class="category === c.key ? 'border-accent bg-accent text-on-accent' : 'border-line text-muted hover:border-accent hover:text-accent'"
          @click="category = c.key"
        >{{ c.label }}</button>
      </div>

      <label for="feedback" class="sr-only">內容</label>
      <textarea
        id="feedback"
        v-model="message"
        rows="7"
        :maxlength="MAX"
        :placeholder="category === 'bug' ? '在哪個頁面、做了什麼、看到什麼' : '想說的話'"
        class="mt-4 block w-full resize-y rounded-md border border-line bg-bg/40 px-3.5 py-3 text-[15px] leading-[1.8] outline-none transition focus:border-accent focus:bg-surface"
      />
      <div class="mt-1 text-right text-xs text-muted tabular-nums">{{ message.length }} / {{ MAX }}</div>

      <p v-if="error" role="alert" class="mt-2 text-sm text-today">{{ error }}</p>
      <div class="mt-3 flex flex-wrap items-center justify-between gap-3">
        <span class="text-xs text-muted">會附上你的帳號、剛才所在的頁面和瀏覽器版本。</span>
        <button
          type="submit"
          :disabled="!message.trim() || sending"
          class="ml-auto shrink-0 rounded-full bg-accent px-5 py-1.5 text-sm font-medium text-on-accent transition disabled:opacity-40"
        >{{ sending ? '送出中…' : '送出' }}</button>
      </div>
    </form>
  </AccountSheet>
</template>
