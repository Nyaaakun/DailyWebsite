<script setup lang="ts">
import { reactive, ref } from 'vue'
import { api } from '../api/client'
import type { TakedownForm } from '../api/types'
import AccountSheet from '../components/AccountSheet.vue'

// Public form (no login) for rights holders. Sent to the site owner; nothing is removed automatically.
const icon = 'M12 3 4 6v6c0 4.5 3.4 8.2 8 9 4.6-.8 8-4.5 8-9V6l-8-3ZM14.5 10a3 3 0 1 0 0 4'

const ROLES = [
  { key: 'owner', label: '權利人本人' },
  { key: 'agent', label: '權利人的代理人' },
  { key: 'other', label: '其他' },
] as const
const KINDS = [
  { key: 'article', label: '文章內容' },
  { key: 'image', label: '圖片' },
  { key: 'synopsis', label: '簡介' },
  { key: 'other', label: '其他' },
] as const
const ACTIONS = [
  { key: 'remove', label: '移除' },
  { key: 'edit', label: '修改內容' },
  { key: 'credit', label: '補上或更正出處' },
] as const

const form = reactive<TakedownForm>({
  role: 'owner',
  name: '',
  email: '',
  locations: '',
  work: '',
  kind: 'article',
  action: 'remove',
  note: '',
  confirm: false,
  website: '',
})
const sending = ref(false)
const sent = ref(false)
const error = ref<string | null>(null)

async function submit() {
  error.value = null
  if (!form.confirm) {
    error.value = '請勾選最下方的確認聲明。'
    return
  }
  sending.value = true
  try {
    await api.sendTakedown({ ...form })
    sent.value = true
    document.getElementById('request')?.scrollIntoView()
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    sending.value = false
  }
}

const field = 'w-full rounded-md border border-line bg-surface px-3 py-2 text-[15px] transition-colors focus:border-accent focus:outline-none'
const pill = (on: boolean) =>
  on ? 'border-accent bg-accent font-medium text-on-accent' : 'border-line bg-surface text-muted hover:border-accent hover:text-fg'
</script>

<template>
  <AccountSheet title="內容來源與著作權" :icon="icon" previous>
    <ul class="space-y-1.5 text-[15px]">
      <li class="dot">新聞、動畫簡介和 ACG 資訊是依公開來源整理的，每則都附原始連結；內容<strong>僅供參考，以原始來源為準</strong>。</li>
      <li class="dot">圖片直接從原網站載入，本站<strong>不儲存</strong>；文章、圖片的著作權屬於原權利人。</li>
      <li class="dot">本站是私人、非營利網站，和各作品官方、新聞媒體沒有關係。</li>
    </ul>

    <h2 id="request" class="mt-8 border-t border-line pt-6 font-serif text-xl font-semibold">著作權與內容移除申請</h2>

    <div v-if="sent" role="status" class="mt-4 rounded-lg bg-accent-soft p-5">
      <p class="font-semibold text-accent">已收到你的申請</p>
      <p class="mt-1.5 text-[15px]">我們確認後會盡快移除或修正，處理結果會寄到你填的 email。</p>
    </div>

    <form v-else class="mt-2 space-y-6" novalidate @submit.prevent="submit">
      <p class="text-[15px]">如果你認為本站使用了你擁有著作權的文章、圖片或簡介，請填寫下方表單。我們確認後會盡快移除或修正。</p>

      <fieldset>
        <legend class="mb-2 font-semibold">你的身分 <span class="text-today">*</span></legend>
        <div class="flex flex-wrap gap-2 text-sm">
          <label v-for="r in ROLES" :key="r.key" class="cursor-pointer rounded-full border px-3.5 py-1.5 transition has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-accent" :class="pill(form.role === r.key)">
            <input v-model="form.role" type="radio" name="role" :value="r.key" class="sr-only" />{{ r.label }}
          </label>
        </div>
      </fieldset>

      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <label class="block">
          <span class="mb-1.5 block font-semibold">姓名或公司名稱 <span class="text-today">*</span></span>
          <input v-model="form.name" required maxlength="100" autocomplete="name" :class="field" />
          <span class="mt-1 block text-xs text-muted">代理人請同時寫代理的對象</span>
        </label>
        <label class="block">
          <span class="mb-1.5 block font-semibold">聯絡 email <span class="text-today">*</span></span>
          <input v-model="form.email" type="email" required maxlength="200" autocomplete="email" :class="field" />
          <span class="mt-1 block text-xs text-muted">用來回覆處理結果</span>
        </label>
      </div>

      <label class="block">
        <span class="mb-1.5 block font-semibold">問題內容在本站的哪裡 <span class="text-today">*</span></span>
        <textarea v-model="form.locations" required maxlength="2000" rows="3" :class="field" placeholder="本站的網址，或新聞標題、動畫名稱；有多筆請分行" />
      </label>

      <label class="block">
        <span class="mb-1.5 block font-semibold">你擁有的原作品 <span class="text-today">*</span></span>
        <textarea v-model="form.work" required maxlength="2000" rows="3" :class="field" placeholder="原文章網址、圖片出處等" />
      </label>

      <fieldset>
        <legend class="mb-2 font-semibold">問題類型 <span class="text-today">*</span></legend>
        <div class="flex flex-wrap gap-2 text-sm">
          <label v-for="k in KINDS" :key="k.key" class="cursor-pointer rounded-full border px-3.5 py-1.5 transition has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-accent" :class="pill(form.kind === k.key)">
            <input v-model="form.kind" type="radio" name="kind" :value="k.key" class="sr-only" />{{ k.label }}
          </label>
        </div>
      </fieldset>

      <fieldset>
        <legend class="mb-2 font-semibold">希望的處理方式 <span class="text-today">*</span></legend>
        <div class="flex flex-wrap gap-2 text-sm">
          <label v-for="a in ACTIONS" :key="a.key" class="cursor-pointer rounded-full border px-3.5 py-1.5 transition has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-accent" :class="pill(form.action === a.key)">
            <input v-model="form.action" type="radio" name="action" :value="a.key" class="sr-only" />{{ a.label }}
          </label>
        </div>
      </fieldset>

      <label class="block">
        <span class="mb-1.5 block font-semibold">補充說明</span>
        <textarea v-model="form.note" maxlength="2000" rows="4" :class="field" />
        <span class="mt-1 block text-right text-xs text-muted tabular-nums">{{ form.note.length }} / 2000</span>
      </label>

      <!-- left empty by people; automated spam fills it -->
      <div aria-hidden="true" class="absolute -left-[9999px] h-px w-px overflow-hidden">
        <label>網站<input v-model="form.website" tabindex="-1" autocomplete="off" /></label>
      </div>

      <label class="flex cursor-pointer items-start gap-2.5 rounded-md bg-surface-2/60 p-3.5 text-[15px]">
        <input v-model="form.confirm" type="checkbox" class="mt-1 size-4 shrink-0 accent-[var(--accent)]" />
        <span>我確認以上內容屬實，且我是權利人或已獲得授權。<span class="text-today">*</span></span>
      </label>

      <p v-if="error" role="alert" class="text-sm text-today">{{ error }}</p>

      <div class="flex flex-wrap items-center gap-3">
        <button
          type="submit"
          :disabled="sending"
          class="rounded-full bg-accent px-6 py-2.5 font-medium text-on-accent transition hover:opacity-90 disabled:opacity-50"
        >{{ sending ? '送出中…' : '送出申請' }}</button>
        <p class="text-xs text-muted">送出的資料只用來處理這次申請，處理完一年後刪除。</p>
      </div>
    </form>
  </AccountSheet>
</template>

<style scoped>
.dot {
  position: relative;
  padding-left: 1.5rem;
}
.dot::before {
  content: '';
  position: absolute;
  top: 0.7em;
  left: 0.375rem;
  width: 0.375rem;
  height: 0.375rem;
  border-radius: 9999px;
  background: color-mix(in srgb, var(--accent) 50%, transparent);
}
</style>
