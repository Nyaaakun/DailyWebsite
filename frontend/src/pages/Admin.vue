<script setup lang="ts">
import { ref } from 'vue'
import { api } from '../api/client'
import type { AccessRequest, AlertLevel, AllowedEmail, BlockedContent, Maintenance, TakedownRequest } from '../api/types'
import Icon from '../components/Icon.vue'
import StateMessage from '../components/StateMessage.vue'
import { user } from '../composables/useAuth'
import { useFetch } from '../composables/useFetch'
import { refreshAdminBadge } from '../composables/useAdminBadge'

const SUBSCRIPTION_LABELS = { news: '新聞', anime: '動畫', acg: 'ACG' } as const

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

const requests = ref<AccessRequest[]>([])
const reqBusy = ref(false)
const reqMessage = ref<{ ok: boolean; text: string } | null>(null)
api.accessRequests().then((r) => (requests.value = r)).catch((e) => (reqMessage.value = { ok: false, text: String(e) }))

async function approve(r: AccessRequest) {
  reqBusy.value = true
  reqMessage.value = null
  try {
    const res = await api.approveRequest(r.email)
    requests.value = res.requests
    refreshAdminBadge(true)
    data.value = res.allowed
    reqMessage.value = res.mailed
      ? { ok: true, text: `已核准 ${r.email}，開通通知信已建立草稿。` }
      : { ok: false, text: `已核准 ${r.email}，但開通通知信沒有建立成功，請自行通知對方。` }
  } catch (e) {
    reqMessage.value = { ok: false, text: e instanceof Error ? e.message : String(e) }
  } finally {
    reqBusy.value = false
  }
}

// 著作權與內容移除申請: open ones first. Marking one done only records it; remove the content yourself.
const takedowns = ref<TakedownRequest[]>([])
const takedownError = ref<string | null>(null)
api.takedownRequests().then((r) => (takedowns.value = r)).catch((e) => (takedownError.value = String(e)))
refreshAdminBadge(true)
const openTakedowns = () => takedowns.value.filter((t) => t.status === 'pending').length
const TAKEDOWN_LABELS: Record<string, string> = {
  owner: '權利人本人', agent: '權利人的代理人', other: '其他',
  article: '文章內容', image: '圖片', synopsis: '簡介',
  remove: '移除', edit: '修改內容', credit: '補上或更正出處',
}
async function takedownDone(t: TakedownRequest) {
  const resolution = prompt(
    `把「${t.name}」的申請標記為已處理。
請簡單寫下怎麼處理的（例如：已移除 12/20 新聞〈…〉；已移除宣傳圖），會留在紀錄裡：`,
  )
  if (resolution === null) return
  try {
    takedowns.value = await api.takedownDone(t.id, resolution)
    refreshAdminBadge(true)
  } catch (e) {
    takedownError.value = e instanceof Error ? e.message : String(e)
  }
}

// Content removed by the admin; imports skip it. Unblocking lets the next import bring it back.
const blocked = ref<BlockedContent[]>([])
const BLOCK_KINDS: Record<string, string> = { image: '圖片', acg: 'ACG 項目', synopsis: '動畫簡介', news_source: '新聞來源' }
api.blocked().then((r) => (blocked.value = r)).catch(() => {})
async function unblock(b: BlockedContent) {
  if (!confirm(`解除「${b.label || b.value}」？之後的匯入可能會再把它帶回來。`)) return
  blocked.value = await api.unblock(b.id)
}

async function reject(r: AccessRequest) {
  if (!confirm(`要拒絕 ${r.email} 的申請嗎？對方之後再登入也不會重新申請，也不會再通知你。`)) return
  reqBusy.value = true
  reqMessage.value = null
  try {
    requests.value = await api.rejectRequest(r.email)
    refreshAdminBadge(true)
    reqMessage.value = { ok: true, text: `已拒絕 ${r.email}。之後想讓他使用，直接加進下方的允許名單即可。` }
  } catch (e) {
    reqMessage.value = { ok: false, text: e instanceof Error ? e.message : String(e) }
  } finally {
    reqBusy.value = false
  }
}

const maint = ref<Maintenance | null>(null)
const maintReason = ref('')
const maintBusy = ref(false)
const maintError = ref<string | null>(null)
api.maintenance().then((m) => (maint.value = m)).catch((e) => (maintError.value = String(e)))

async function toggleMaintenance() {
  if (!maint.value) return
  const on = !maint.value.on
  if (on && !confirm('確定要開啟維護模式？除了管理者以外，所有人都會無法使用網站，本機匯入也會暫停。')) return
  maintBusy.value = true
  maintError.value = null
  try {
    maint.value = await api.setMaintenance(on, maintReason.value)
    maintReason.value = ''
  } catch (e) {
    maintError.value = e instanceof Error ? e.message : String(e)
  } finally {
    maintBusy.value = false
  }
}

const ALERT_LEVELS: { level: AlertLevel; label: string }[] = [
  { level: 'critical', label: 'critical' },
  { level: 'error', label: 'error' },
  { level: 'warning', label: 'warning' },
]
const alertBusy = ref(false)
const alertMessage = ref<{ ok: boolean; text: string } | null>(null)

async function testAlert(level: AlertLevel) {
  alertBusy.value = true
  alertMessage.value = null
  try {
    const { sent } = await api.testAlert(level)
    alertMessage.value = sent
      ? { ok: true, text: `已建立 ${level} 測試警報草稿，主旨是「DailyWebsiteAlert: [${level}] 測試警報」。` }
      : { ok: false, text: '沒有建立草稿。請確認 Vercel 已設定 APPS_SCRIPT_URL 和 APPS_SCRIPT_SECRET，細節可看 Vercel 的 Logs。' }
  } catch (e) {
    alertMessage.value = { ok: false, text: e instanceof Error ? e.message : String(e) }
  } finally {
    alertBusy.value = false
  }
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

const ICONS = {
  inbox: 'M4 13h4l1.5 3h5L16 13h4M4 13l2.5-8h11l2.5 8v6H4v-6Z',
  people: 'M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7Zm-6 9a6 6 0 0 1 12 0M16 4.5a3.5 3.5 0 0 1 0 6.5M18 14a6 6 0 0 1 3 6',
  power: 'M12 3v8M7 6.3a7 7 0 1 0 10 0',
  bell: 'M6 16V11a6 6 0 0 1 12 0v5l2 2H4l2-2ZM10 20a2 2 0 0 0 4 0',
}
</script>

<template>
  <div class="max-w-[46rem]">
    <h1 class="mb-5 font-serif text-2xl font-semibold md:text-3xl">管理</h1>

    <!-- At-a-glance status: what needs attention first. -->
    <dl class="mb-6 grid grid-cols-3 gap-2 text-center sm:gap-3">
      <div class="rounded-lg bg-surface px-2 py-3 shadow-[0_1px_0_var(--border)]" :class="requests.length ? 'ring-2 ring-accent' : ''">
        <dt class="text-xs text-muted">待處理申請</dt>
        <dd class="mt-1 font-serif text-2xl font-black tabular-nums" :class="requests.length ? 'text-accent' : ''">{{ requests.length }}</dd>
      </div>
      <div class="rounded-lg bg-surface px-2 py-3 shadow-[0_1px_0_var(--border)]">
        <dt class="text-xs text-muted">允許帳號</dt>
        <dd class="mt-1 font-serif text-2xl font-black tabular-nums">{{ data?.length ?? '–' }}</dd>
      </div>
      <div class="rounded-lg px-2 py-3 shadow-[0_1px_0_var(--border)]" :class="maint?.on ? 'bg-today-soft' : 'bg-surface'">
        <dt class="text-xs text-muted">網站狀態</dt>
        <dd class="mt-1.5 flex items-center justify-center gap-1.5 text-[15px] font-semibold" :class="maint?.on ? 'text-today' : 'text-accent'">
          <span class="size-2 rounded-full" :class="maint?.on ? 'bg-today' : 'bg-accent'" />
          {{ maint ? (maint.on ? '維護中' : '正常') : '–' }}
        </dd>
      </div>
    </dl>

    <section v-if="requests.length || reqMessage" class="mb-6 rounded-lg border-l-4 border-accent bg-accent-soft p-5 md:p-6">
      <h2 class="flex items-center gap-2 font-serif text-lg font-semibold">
        <Icon :d="ICONS.inbox" :size="20" class="text-accent" />使用申請
        <span v-if="requests.length" class="rounded-full bg-accent px-2 py-0.5 font-sans text-xs font-medium text-on-accent">{{ requests.length }}</span>
      </h2>
      <p class="mt-1 text-sm leading-relaxed text-muted">核准後會加入允許名單，並寄一封開通通知給對方。</p>
      <p
        v-if="reqMessage"
        role="status"
        class="mt-3 rounded-md px-4 py-2.5 text-sm"
        :class="reqMessage.ok ? 'bg-surface text-accent' : 'bg-today-soft text-today'"
      >
        {{ reqMessage.text }}
      </p>
      <ul v-if="requests.length" class="mt-3 space-y-2">
        <li v-for="r in requests" :key="r.email" class="flex flex-wrap items-center gap-3 rounded-md bg-surface p-3">
          <img v-if="r.picture" :src="r.picture" alt="" referrerpolicy="no-referrer" class="size-10 shrink-0 rounded-full" />
          <span v-else class="grid size-10 shrink-0 place-items-center rounded-full bg-accent-soft font-semibold text-accent">{{ (r.name || r.email).slice(0, 1) }}</span>
          <div class="min-w-0 flex-1">
            <p class="truncate text-[15px] font-medium">{{ r.name }}</p>
            <p class="truncate text-xs text-muted">
              {{ r.email }}，{{ formatTime(r.created_at) }} 申請<template v-if="r.attempts > 1">，嘗試登入 {{ r.attempts }} 次</template>
            </p>
          </div>
          <div class="flex shrink-0 gap-2">
            <button
              type="button"
              :disabled="reqBusy"
              class="rounded-full bg-accent px-4 py-1.5 text-sm font-medium text-on-accent transition disabled:opacity-50"
              @click="approve(r)"
            >核准</button>
            <button
              type="button"
              :disabled="reqBusy"
              class="rounded-full px-3 py-1.5 text-sm text-today transition hover:bg-today-soft disabled:opacity-50"
              @click="reject(r)"
            >拒絕</button>
          </div>
        </li>
      </ul>
    </section>

    <section
      class="mb-6 rounded-lg border-l-4 p-5 md:p-6"
      :class="openTakedowns() ? 'border-today bg-today-soft' : 'border-line bg-surface shadow-[0_1px_0_var(--border)]'"
    >
      <h2 class="flex items-center gap-2 font-serif text-lg font-semibold">
        <Icon :d="ICONS.inbox" :size="20" class="text-today" />著作權與內容移除申請
        <span v-if="openTakedowns()" class="rounded-full bg-today px-2 py-0.5 font-sans text-xs font-medium text-white">{{ openTakedowns() }}</span>
      </h2>
      <p class="mt-1 text-sm leading-relaxed text-muted">網站不會自動移除內容。管理者在新聞頁、動畫資訊卡和 ACG 卡片上會看到紅色的「移除」按鈕；處理完再按「標記已處理」並寫下處理方式。已處理的申請一年後自動刪除。</p>
      <p v-if="takedownError" role="alert" class="mt-3 rounded-md bg-surface px-4 py-2.5 text-sm text-today">{{ takedownError }}</p>
      <p v-if="!takedowns.length && !takedownError" class="mt-3 text-sm text-muted">目前沒有申請。</p>
      <ul v-else class="mt-3 space-y-2">
        <li v-for="t in takedowns" :key="t.id" class="rounded-md bg-surface p-4 ring-1 ring-line" :class="t.status === 'done' && 'opacity-60'">
          <div class="flex flex-wrap items-start gap-3">
            <div class="min-w-0 flex-1">
              <p class="text-[15px] font-medium">{{ t.name }}<span class="ml-2 text-xs font-normal text-muted">{{ TAKEDOWN_LABELS[t.role] }}</span></p>
              <p class="text-xs text-muted">
                {{ t.email }}，{{ formatTime(t.created_at) }} 送出｜{{ TAKEDOWN_LABELS[t.kind] }}｜希望{{ TAKEDOWN_LABELS[t.action] }}
              </p>
            </div>
            <button
              v-if="t.status === 'pending'"
              type="button"
              class="shrink-0 rounded-full bg-accent px-4 py-1.5 text-sm font-medium text-on-accent transition"
              @click="takedownDone(t)"
            >標記已處理</button>
            <span v-else class="shrink-0 text-xs text-muted">{{ formatTime(t.handled_at!) }} 已處理</span>
          </div>
          <dl class="mt-3 grid gap-2 text-sm">
            <div><dt class="text-xs text-muted">本站的內容位置</dt><dd class="whitespace-pre-line break-all">{{ t.locations }}</dd></div>
            <div><dt class="text-xs text-muted">對方的原作品</dt><dd class="whitespace-pre-line break-all">{{ t.work }}</dd></div>
            <div v-if="t.note"><dt class="text-xs text-muted">補充說明</dt><dd class="whitespace-pre-line">{{ t.note }}</dd></div>
            <div v-if="t.resolution"><dt class="text-xs text-muted">處理方式</dt><dd class="whitespace-pre-line">{{ t.resolution }}</dd></div>
          </dl>
        </li>
      </ul>
    </section>

    <section v-if="blocked.length" class="mb-6 rounded-lg bg-surface p-5 shadow-[0_1px_0_var(--border)] md:p-6">
      <h2 class="flex items-center gap-2 font-serif text-lg font-semibold">
        <Icon :d="ICONS.inbox" :size="20" class="text-muted" />已移除的內容
        <span class="font-sans text-sm font-normal text-muted">{{ blocked.length }}</span>
      </h2>
      <p class="mt-1 text-sm leading-relaxed text-muted">這些內容被移除後，之後的匯入會自動略過並寄警告信。解除後，下次匯入可能會再出現。</p>
      <ul class="mt-3 divide-y divide-line text-sm">
        <li v-for="b in blocked" :key="b.id" class="flex items-center gap-3 py-2">
          <span class="shrink-0 rounded-full bg-surface-2 px-2 py-0.5 text-xs text-muted">{{ BLOCK_KINDS[b.kind] ?? b.kind }}</span>
          <span class="min-w-0 flex-1">
            <span class="block truncate">{{ b.label || b.value }}</span>
            <span v-if="b.label && b.value !== b.label" class="block truncate text-xs text-muted">{{ b.value }}</span>
          </span>
          <span class="shrink-0 text-xs text-muted">{{ formatTime(b.created_at) }}</span>
          <button type="button" class="shrink-0 rounded-full px-3 py-1 text-xs text-accent hover:bg-accent-soft" @click="unblock(b)">解除</button>
        </li>
      </ul>
    </section>

    <section class="rounded-lg bg-surface p-5 shadow-[0_1px_0_var(--border)] md:p-6">
      <h2 class="flex items-center gap-2 font-serif text-lg font-semibold">
        <Icon :d="ICONS.people" :size="20" class="text-accent" />允許登入的帳號
      </h2>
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
        >加入</button>
      </form>

      <p
        v-if="message"
        role="status"
        class="mt-3 rounded-md px-4 py-2.5 text-sm"
        :class="message.ok ? 'bg-accent-soft text-accent' : 'bg-today-soft text-today'"
      >
        {{ message.text }}
      </p>

      <StateMessage :loading="loading && !data" :error="error" :empty="!!data && !data.length" empty-text="名單是空的。" />

      <ul v-if="data?.length" class="mt-4 divide-y divide-line">
        <li v-for="row in data" :key="row.email" class="flex items-center gap-3 py-3">
          <span
            class="grid size-9 shrink-0 place-items-center rounded-full text-sm font-semibold"
            :class="row.last_login_at ? 'bg-accent-soft text-accent' : 'bg-surface-2 text-muted'"
          >{{ (row.name || row.email).slice(0, 1).toUpperCase() }}</span>
          <div class="min-w-0 flex-1">
            <p class="truncate text-[15px]">
              {{ row.email }}
              <span v-if="row.email === user?.email" class="ml-1 text-xs text-accent">（你）</span>
            </p>
            <p class="mt-0.5 truncate text-xs text-muted">
              <template v-if="row.last_login_at">{{ row.name }}，最後登入 {{ formatTime(row.last_login_at) }}</template>
              <template v-else>還沒登入過</template>
            </p>
            <p v-if="row.subscriptions.length" class="mt-1.5 flex flex-wrap gap-1 text-xs">
              <span
                v-for="k in row.subscriptions"
                :key="k"
                class="rounded-full bg-accent-soft px-2 py-0.5 text-accent"
              >{{ SUBSCRIPTION_LABELS[k] }}</span>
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
          >移除</button>
        </li>
      </ul>
    </section>

    <div class="mt-6 grid gap-6 md:grid-cols-2">
      <section
        class="rounded-lg p-5 shadow-[0_1px_0_var(--border)] md:p-6"
        :class="maint?.on ? 'border-l-4 border-today bg-today-soft' : 'bg-surface'"
      >
        <h2 class="flex items-center gap-2 font-serif text-lg font-semibold">
          <Icon :d="ICONS.power" :size="20" :class="maint?.on ? 'text-today' : 'text-accent'" />維護模式
        </h2>
        <p class="mt-1 text-sm leading-relaxed text-muted">
          緊急停止開關。開啟後幾秒內生效：除了管理者，所有人都只會看到「暫停服務中」，資料匯入與寄信也會停止。管理者仍可正常使用網站。
        </p>
        <p v-if="maintError" role="alert" class="mt-3 text-sm text-today">{{ maintError }}</p>
        <template v-if="maint">
          <p v-if="maint.on" class="mt-3 text-sm">
            <strong class="text-today">維護中</strong>
            <span v-if="maint.since" class="ml-1 text-xs text-muted">（{{ formatTime(maint.since) }} 開啟）</span>
            <span v-if="maint.reason" class="mt-1 block text-muted">原因：{{ maint.reason }}</span>
          </p>
          <form class="mt-4 flex flex-col gap-2" @submit.prevent="toggleMaintenance">
            <template v-if="!maint.on">
              <label for="maint-reason" class="sr-only">原因（會顯示給使用者）</label>
              <input
                id="maint-reason"
                v-model="maintReason"
                maxlength="200"
                placeholder="原因（選填，會顯示給使用者）"
                class="rounded-full border border-line bg-bg px-4 py-2 text-[15px] outline-none focus:border-accent"
              />
            </template>
            <button
              type="submit"
              :disabled="maintBusy"
              class="self-start rounded-full px-5 py-2 text-sm font-medium text-on-accent transition disabled:opacity-50"
              :class="maint.on ? 'bg-accent' : 'bg-today'"
            >{{ maint.on ? '解除維護模式' : '開啟維護模式' }}</button>
          </form>
        </template>
      </section>

      <section class="rounded-lg bg-surface p-5 shadow-[0_1px_0_var(--border)] md:p-6">
        <h2 class="flex items-center gap-2 font-serif text-lg font-semibold">
          <Icon :d="ICONS.bell" :size="20" class="text-accent" />問題警報
        </h2>
        <p class="mt-1 text-sm leading-relaxed text-muted">
          網站出問題時，會在 Gmail 建立主旨為「DailyWebsiteAlert: [等級] 內容」的草稿，由寄信程式寄給你。同一個問題在冷卻時間內只寄一封：critical 15 分鐘、error 1 小時、warning 24 小時。發生 critical 時網站會自動進入維護模式；測試警報不會。
        </p>
        <p class="mt-4 text-sm text-muted">寄測試警報</p>
        <div class="mt-2 flex flex-wrap gap-2">
          <button
            v-for="a in ALERT_LEVELS"
            :key="a.level"
            type="button"
            :disabled="alertBusy"
            class="rounded-full border border-line px-3 py-1 text-sm transition hover:border-accent hover:text-accent disabled:opacity-50"
            @click="testAlert(a.level)"
          >{{ a.label }}</button>
        </div>
        <p
          v-if="alertMessage"
          role="status"
          class="mt-3 rounded-md px-4 py-2.5 text-sm"
          :class="alertMessage.ok ? 'bg-accent-soft text-accent' : 'bg-today-soft text-today'"
        >
          {{ alertMessage.text }}
        </p>
      </section>
    </div>
  </div>
</template>
