<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { forgetUser, logout, user } from '../composables/useAuth'
import { close as closePlayer } from '../composables/useSpeech'

const router = useRouter()

async function signOut() {
  closePlayer()
  await logout()
  router.replace('/login')
}

// Feedback: mailed to the site owner. The page the user came from helps locate the problem.
const CATEGORIES = [
  { key: 'bug', label: '問題' },
  { key: 'idea', label: '建議' },
  { key: 'other', label: '其他' },
] as const
const from = typeof router.options.history.state.back === 'string' ? router.options.history.state.back : ''
const category = ref<'bug' | 'idea' | 'other'>('bug')
const message = ref('')
const sending = ref(false)
const sent = ref(false)
const feedbackError = ref<string | null>(null)

async function sendFeedback() {
  sending.value = true
  feedbackError.value = null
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
    feedbackError.value = e instanceof Error ? e.message : String(e)
  } finally {
    sending.value = false
  }
}

// Deleting needs the word typed out, so it can't happen from a stray tap.
const WORD = '刪除'
const opening = ref(false)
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
    <section class="flex items-center gap-4">
      <img v-if="user.picture" :src="user.picture" alt="" referrerpolicy="no-referrer" class="size-14 rounded-full" />
      <span
        v-else
        class="grid size-14 place-items-center rounded-full bg-accent-soft text-xl font-semibold text-accent"
      >{{ user.name.slice(0, 1) }}</span>
      <div class="min-w-0 flex-1">
        <h1 class="truncate font-serif text-2xl font-semibold">{{ user.name }}</h1>
        <p class="truncate text-sm text-muted">{{ user.email }}{{ user.is_admin ? '・管理者' : '' }}</p>
      </div>
      <button
        type="button"
        class="shrink-0 rounded-full border border-line px-3.5 py-1 text-sm text-muted transition hover:border-accent hover:text-accent"
        @click="signOut"
      >登出</button>
    </section>

    <h2 class="mt-10 font-serif text-xl font-semibold">使用說明</h2>

    <h3 class="mt-5 font-semibold">首頁</h3>
    <p class="mt-1 text-[15px]">
      上方的跑馬燈會輪流顯示今天的新聞、你追蹤的動畫更新和本週的 ACG 項目，按一下可以進到對應的頁面。
    </p>

    <h3 class="mt-5 font-semibold">新聞</h3>
    <ul class="mt-1 list-disc space-y-1 pl-5 text-[15px]">
      <li>每天整理國際和科技新聞各 5 篇，每篇有完整內容、觀點分析和資料來源。</li>
      <li>文章頁的「朗讀」會把文章唸出來。下方的播放器可以暫停、調整速度，打開「連續播放」會接著唸下一篇。</li>
    </ul>

    <h3 class="mt-5 font-semibold">動畫</h3>
    <ul class="mt-1 list-disc space-y-1 pl-5 text-[15px]">
      <li>週期表依星期列出動畫，反灰的作品沒有出現在那一天最近一次的更新裡。</li>
      <li>點作品可以看簡介、台灣觀看平台，也可以「追蹤」和評 1～5 星。追蹤的作品有藍色左框，也會列在「追蹤清單」。</li>
      <li>用「搜尋動畫」可以找到作品直接追蹤。</li>
    </ul>

    <h3 class="mt-5 font-semibold">ACG</h3>
    <ul class="mt-1 list-disc space-y-1 pl-5 text-[15px]">
      <li>列出近期的動畫電影、遊戲、書、活動、演唱會和周邊，可以用分類、地區篩選。</li>
      <li>有售票日期的項目，在開賣那天也會出現一次，標「開賣」。</li>
      <li>跟你追蹤的動畫有關的項目，會標「你追蹤的動畫」。</li>
      <li>按鈴鐺「追蹤」的項目，在開賣、開始（或多天活動最後一天）的前一天會寄提醒信。</li>
    </ul>

    <h3 class="mt-5 font-semibold">Email 通知</h3>
    <p class="mt-1 text-[15px]">
      新聞、動畫、ACG 頁上方各有「訂閱 email」按鈕，各自獨立。新聞是每天的摘要，動畫是你追蹤的作品更新，ACG 是你追蹤的項目提醒。再按一次「已訂閱」就會取消。
    </p>

    <h3 class="mt-5 font-semibold">其他</h3>
    <ul class="mt-1 list-disc space-y-1 pl-5 text-[15px]">
      <li>右上角可以切換亮色和暗色。</li>
      <li>手機瀏覽器選「加到主畫面」，就能像 App 一樣打開。</li>
      <li>登入會一直保持，常用會自動延長。追蹤、評分和訂閱只有你自己看得到。</li>
    </ul>

    <h2 class="mt-10 font-serif text-xl font-semibold">回報問題</h2>
    <p class="mt-2 text-[15px]">遇到問題或有想要的功能，寫在這裡會寄給網站管理者。</p>
    <div v-if="sent" role="status" class="mt-4 rounded-lg bg-accent-soft px-4 py-3 text-[15px]">
      <p class="font-semibold text-accent">已送出，謝謝你的回報</p>
      <button type="button" class="mt-1 text-sm text-muted underline underline-offset-4 hover:text-fg" @click="sent = false">
        再寫一則
      </button>
    </div>
    <form v-else class="mt-4" @submit.prevent="message.trim() && sendFeedback()">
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
        rows="5"
        maxlength="2000"
        :placeholder="category === 'bug' ? '在哪個頁面、做了什麼、看到什麼' : '想說的話'"
        class="mt-3 block w-full rounded-md border border-line bg-surface px-3 py-2 text-[15px] outline-none focus:border-accent"
      />
      <p v-if="feedbackError" role="alert" class="mt-2 text-sm text-today">{{ feedbackError }}</p>
      <div class="mt-2 flex items-center justify-between gap-3">
        <span class="text-xs text-muted">會附上你的帳號、剛才所在的頁面和瀏覽器版本，方便找問題。</span>
        <button
          type="submit"
          :disabled="!message.trim() || sending"
          class="shrink-0 rounded-full bg-accent px-4 py-1.5 text-sm font-medium text-on-accent transition disabled:opacity-40"
        >{{ sending ? '送出中…' : '送出' }}</button>
      </div>
    </form>

    <h2 class="mt-10 font-serif text-xl font-semibold">刪除帳號</h2>
    <p v-if="user.is_admin" class="mt-2 text-[15px] text-muted">管理者帳號不能在這裡刪除。</p>
    <template v-else>
      <p class="mt-2 text-[15px]">
        會永久刪除你的帳號，以及動畫的追蹤和評分、ACG 的追蹤、email 訂閱和登入紀錄，<strong>刪除後無法復原</strong>。
        你的帳號也會從允許名單移除，之後想再使用要重新送出申請。
      </p>
      <button
        v-if="!opening"
        type="button"
        class="mt-4 rounded-full border border-today px-4 py-1.5 text-sm text-today transition hover:bg-today-soft"
        @click="opening = true"
      >刪除我的帳號</button>
      <form v-else class="mt-4 rounded-lg border border-today bg-today-soft p-4" @submit.prevent="ready && deleteAccount()">
        <label for="confirm-delete" class="text-sm">請輸入「{{ WORD }}」確認：</label>
        <input
          id="confirm-delete"
          v-model="typed"
          autocomplete="off"
          class="mt-2 block w-full rounded-md border border-line bg-surface px-3 py-2 outline-none focus:border-today"
        />
        <p v-if="error" role="alert" class="mt-2 text-sm text-today">{{ error }}</p>
        <div class="mt-3 flex gap-2">
          <button
            type="submit"
            :disabled="!ready || busy"
            class="rounded-full bg-today px-4 py-1.5 text-sm font-medium text-white transition disabled:opacity-40"
          >{{ busy ? '刪除中…' : '永久刪除' }}</button>
          <button
            type="button"
            class="rounded-full px-4 py-1.5 text-sm text-muted hover:text-fg"
            @click="opening = false; typed = ''; error = null"
          >取消</button>
        </div>
      </form>
    </template>

    <p class="mt-10 text-sm text-muted">
      網站會存哪些資料，請看<RouterLink to="/privacy" class="underline underline-offset-4 hover:text-accent">隱私權政策</RouterLink>。
    </p>
  </div>
</template>
