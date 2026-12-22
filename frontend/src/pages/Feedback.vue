<script setup lang="ts">
import { ref } from 'vue'
import { useRoute } from 'vue-router'

// Feedback is mailed to the site owner. The page the user came from (passed by the account page) helps locate the problem.
const route = useRoute()
const from = typeof route.query.from === 'string' ? route.query.from.slice(0, 200) : ''

const CATEGORIES = [
  { key: 'bug', label: '問題' },
  { key: 'idea', label: '建議' },
  { key: 'other', label: '其他' },
] as const
const category = ref<'bug' | 'idea' | 'other'>('bug')
const message = ref('')
const sending = ref(false)
const sent = ref(false)
const error = ref<string | null>(null)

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
  <div class="max-w-[40rem] leading-relaxed">
    <RouterLink to="/account" class="mb-4 inline-block text-sm text-muted hover:text-accent">← 返回帳號</RouterLink>
    <h1 class="font-serif text-2xl font-semibold">回報問題</h1>
    <p class="mt-2 text-[15px]">遇到問題或有想要的功能，寫在這裡會寄給網站管理者。</p>

    <div v-if="sent" role="status" class="mt-5 rounded-lg bg-accent-soft px-4 py-3 text-[15px]">
      <p class="font-semibold text-accent">已送出，謝謝你的回報</p>
      <button type="button" class="mt-1 text-sm text-muted underline underline-offset-4 hover:text-fg" @click="sent = false">
        再寫一則
      </button>
    </div>
    <form v-else class="mt-5" @submit.prevent="message.trim() && send()">
      <div class="flex gap-2 text-sm" role="radiogroup" aria-label="類型">
        <button
          v-for="c in CATEGORIES"
          :key="c.key"
          type="button"
          role="radio"
          :aria-checked="category === c.key"
          class="rounded-full border px-3 py-1 transition"
          :class="category === c.key ? 'border-accent bg-accent-soft text-accent' : 'border-line text-muted hover:text-fg'"
          @click="category = c.key"
        >{{ c.label }}</button>
      </div>
      <label for="feedback" class="sr-only">內容</label>
      <textarea
        id="feedback"
        v-model="message"
        rows="7"
        maxlength="2000"
        :placeholder="category === 'bug' ? '在哪個頁面、做了什麼、看到什麼' : '想說的話'"
        class="mt-3 block w-full rounded-md border border-line bg-surface px-3 py-2 text-[15px] outline-none focus:border-accent"
      />
      <p v-if="error" role="alert" class="mt-2 text-sm text-today">{{ error }}</p>
      <div class="mt-2 flex items-center justify-between gap-3">
        <span class="text-xs text-muted">會附上你的帳號、剛才所在的頁面和瀏覽器版本，方便找問題。</span>
        <button
          type="submit"
          :disabled="!message.trim() || sending"
          class="shrink-0 rounded-full bg-accent px-4 py-1.5 text-sm font-medium text-on-accent transition disabled:opacity-40"
        >{{ sending ? '送出中…' : '送出' }}</button>
      </div>
    </form>
  </div>
</template>
