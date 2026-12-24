<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { api } from '../api/client'
import type { AcgItem, AcgKind, AcgList } from '../api/types'
import DateField from '../components/DateField.vue'
import AdminButton from '../components/AdminButton.vue'
import BackToTop from '../components/BackToTop.vue'
import Icon from '../components/Icon.vue'
import ImageCredit from '../components/ImageCredit.vue'
import SearchBox from '../components/SearchBox.vue'
import StateMessage from '../components/StateMessage.vue'
import SubscribeButton from '../components/SubscribeButton.vue'
import { formatShort, mondayIndex, WEEKDAYS } from '../utils/date'

const KINDS: { key: AcgKind; label: string; icon: string }[] = [
  { key: 'movie', label: '電影', icon: 'M4 5h16v14H4zM8 5v14M16 5v14M4 9.5h4M4 14.5h4M16 9.5h4M16 14.5h4' },
  { key: 'game', label: '遊戲', icon: 'M7 8h10a4 4 0 0 1 4 4v1.5a2.5 2.5 0 0 1-4.6 1.4L15 13H9l-1.4 1.9A2.5 2.5 0 0 1 3 13.5V12a4 4 0 0 1 4-4ZM8 10v3M6.5 11.5h3M15.5 11h.01M17.5 12.5h.01' },
  { key: 'book', label: '書', icon: 'M4 5h5a3 3 0 0 1 3 3v11a2 2 0 0 0-2-2H4zM20 5h-5a3 3 0 0 0-3 3v11a2 2 0 0 1 2-2h6z' },
  { key: 'event', label: '活動', icon: 'M3 8V6h18v2a2 2 0 0 0 0 4v2a2 2 0 0 0 0 4v0H3v0a2 2 0 0 0 0-4v-2a2 2 0 0 0 0-4ZM9 6v12' },
  { key: 'concert', label: '演唱會', icon: 'M9 18V6l10-2v12M9 18a2 2 0 1 1-4 0 2 2 0 0 1 4 0ZM19 16a2 2 0 1 1-4 0 2 2 0 0 1 4 0Z' },
  { key: 'goods', label: '周邊', icon: 'M5 8h14l-1 12H6zM9 8a3 3 0 0 1 6 0' },
]
const KIND_ICON = Object.fromEntries(KINDS.map((k) => [k.key, k.icon])) as Record<AcgKind, string>
const KIND_LABEL = Object.fromEntries(KINDS.map((k) => [k.key, k.label])) as Record<AcgKind, string>

const data = ref<AcgList | null>(null)
const loading = ref(true)
const error = ref<string | null>(null)
async function load() {
  loading.value = true
  error.value = null
  try {
    data.value = await api.acg()
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    loading.value = false
  }
}
load()

const kind = ref<AcgKind | null>(null)
const region = ref<'all' | 'tw' | 'jp'>('all')
const trackedOnly = ref(false)
const q = ref('')
const from = ref('')
const to = ref('')

// Ended items are not listed; they only turn up while searching (by words or by dates).
const searching = computed(() => !!(q.value.trim() || from.value || to.value))
const pastData = ref<AcgList | null>(null)
const pastLoading = ref(false)
watch(searching, async (on) => {
  if (!on || pastData.value || pastLoading.value) return
  pastLoading.value = true
  try {
    pastData.value = await api.acg(true)
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    pastLoading.value = false
  }
})
const pastIds = computed(() => new Set((pastData.value?.items ?? []).map((i) => i.id)))
const isPast = (i: AcgItem) => pastIds.value.has(i.id)
const pool = computed(() => [...(data.value?.items ?? []), ...(searching.value ? pastData.value?.items ?? [] : [])])

// An item is in the picked period if any of its days falls inside it; a ticket-sale card if its sale date does.
const overlaps = (start: string | null, end: string | null) =>
  !!start && (!from.value || (end || start) >= from.value) && (!to.value || start <= to.value)
function clearDates() {
  from.value = ''
  to.value = ''
}
// Matches title, summary, related show, place, platforms, notes and source names; case-insensitive.
const matches = (i: AcgItem, needle: string) =>
  [i.title, i.summary, i.related, i.location, i.platforms.join(' '), i.date_note, i.sale_note, KIND_LABEL[i.kind], ...i.sources.map((s) => s.name)]
    .join('\n')
    .toLowerCase()
    .includes(needle)

const filtered = computed(() =>
  pool.value.filter(
    (i) =>
      (!kind.value || i.kind === kind.value) &&
      (region.value === 'all' || i.region === region.value) &&
      (!trackedOnly.value || i.is_tracked) &&
      (!q.value.trim() || matches(i, q.value.trim().toLowerCase())),
  ),
)

function addDays(iso: string, n: number) {
  const [y, m, d] = iso.split('-').map(Number)
  const t = new Date(y, m - 1, d + n)
  return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, '0')}-${String(t.getDate()).padStart(2, '0')}`
}

// An item with an upcoming ticket sale shows twice: on its sale date and on its own date.
interface Entry {
  key: string
  item: AcgItem
  sale: boolean
  date: string | null
}

const entries = computed<Entry[]>(() => {
  const today = data.value?.today ?? ''
  const out: Entry[] = []
  for (const i of filtered.value) {
    const dated = !from.value && !to.value
    if (dated || overlaps(i.starts_on, i.ends_on)) out.push({ key: `${i.id}`, item: i, sale: false, date: i.starts_on })
    if (!isPast(i) && i.sale_on && i.sale_on >= today && i.status !== 'cancelled' && (dated || overlaps(i.sale_on, i.sale_on)))
      out.push({ key: `${i.id}-sale`, item: i, sale: true, date: i.sale_on })
  }
  out.sort((a, b) => (a.date ?? '9999') .localeCompare(b.date ?? '9999') || a.item.title.localeCompare(b.item.title))
  return out
})

const RECENT = '最近 7 天發售・上映'
const FIXED = [RECENT, '進行中・今天', '本週', '下週']

const groups = computed(() => {
  const today = data.value?.today
  if (!today) return []
  const endOfWeek = addDays(today, 6 - mondayIndex(today))
  const endOfNext = addDays(endOfWeek, 7)
  const map = new Map<string, Entry[]>()
  const put = (label: string, e: Entry) => map.set(label, [...(map.get(label) ?? []), e])
  for (const e of entries.value) {
    const s = e.date
    let label: string
    if (isPast(e.item)) label = s ? `已結束・${s.slice(0, 4)} 年 ${Number(s.slice(5, 7))} 月` : '已結束'
    else if (!s) label = '日期未定'
    else if (s < today && !e.sale && !e.item.ends_on) label = RECENT
    else if (s <= today) label = '進行中・今天'
    else if (s <= endOfWeek) label = '本週'
    else if (s <= endOfNext) label = '下週'
    else label = `${s.slice(0, 4)} 年 ${Number(s.slice(5, 7))} 月`
    put(label, e)
  }
  // Upcoming groups first; ended ones after them, newest month first.
  const rank = (l: string) => (FIXED.includes(l) ? FIXED.indexOf(l) : l === '日期未定' ? 99 : l.startsWith('已結束') ? 100 : 10)
  return [...map.entries()]
    .map(([label, items]) => ({ label, items: label.startsWith('已結束') ? items.reverse() : items }))
    .sort((a, b) => rank(a.label) - rank(b.label) || (rank(a.label) === 100 ? b.label.localeCompare(a.label, 'en', { numeric: true }) : 0))
})

// The ticket stub on the left of each card: month, big day number, weekday (or the end date for multi-day items).
function stub(e: Entry) {
  const s = e.date
  if (!s) return { month: '日期', day: '未定', foot: '' }
  const i = e.item
  const multi = !e.sale && i.ends_on && i.ends_on !== i.starts_on
  return {
    month: `${Number(s.slice(5, 7))} 月`,
    day: String(Number(s.slice(8))),
    foot: multi ? `至 ${formatShort(i.ends_on!)}` : WEEKDAYS[mondayIndex(s)],
  }
}

function dateText(i: AcgItem) {
  if (!i.starts_on) return i.date_note || '未定'
  const start = formatShort(i.starts_on)
  if (i.ends_on && i.ends_on !== i.starts_on) return `${start}–${formatShort(i.ends_on)}`
  return start
}

function saleText(i: AcgItem) {
  return i.sale_on ? `售票 ${formatShort(i.sale_on)}${i.sale_note ? ` ${i.sale_note}` : ''}` : ''
}

function meta(i: AcgItem) {
  return [saleText(i), i.location, i.platforms.join(' / '), i.related && `《${i.related}》`, i.date_note]
    .filter(Boolean)
    .join('｜')
}

// Images that failed to load are hidden instead of showing a broken icon.
const broken = reactive(new Set<number>())

// Where the title and picture link to: the official site, or the first source when there is none.
const linkOf = (i: AcgItem) => i.url || i.sources.find((s) => s.url)?.url || ''

// Shown next to every link so the destination is visible before clicking.
function host(url: string) {
  try {
    return new URL(url).hostname.replace(/^www\./, '')
  } catch {
    return url
  }
}

const busy = ref<number | null>(null)
const trackError = ref<string | null>(null)
async function toggleTrack(i: AcgItem) {
  busy.value = i.id
  trackError.value = null
  try {
    const updated = await api.trackAcg(i.id, !i.is_tracked)
    Object.assign(i, updated)
  } catch (e) {
    trackError.value = e instanceof Error ? e.message : String(e)
  } finally {
    busy.value = null
  }
}

const calendarIcon = 'M4 6h16v14H4zM4 10h16M8 3v4M16 3v4'
// After the admin removes an item, drop it from both lists without reloading.
function dropItem(id: number) {
  for (const list of [data.value, pastData.value]) if (list) list.items = list.items.filter((i) => i.id !== id)
}

const bell = 'M6 16V11a6 6 0 0 1 12 0v5l2 2H4l2-2ZM10 20a2 2 0 0 0 4 0'
</script>

<template>
  <div class="mx-auto max-w-6xl">
    <div class="mb-5 flex flex-wrap items-center gap-3">
      <h1 class="font-serif text-2xl font-semibold md:text-3xl">ACG 新品與活動</h1>
      <div class="order-last flex w-full flex-wrap items-center gap-2 sm:order-none sm:ml-auto sm:w-auto sm:flex-nowrap">
        <SearchBox v-model="q" placeholder="搜尋名稱、地點、相關作品…" class="w-full sm:w-56" />
        <!-- period search: either end may be left open -->
        <div class="flex flex-1 items-center gap-1 rounded-full border border-line bg-surface px-3 py-1.5 text-sm focus-within:border-accent sm:flex-none">
          <Icon :d="calendarIcon" :size="16" class="shrink-0 text-muted" />
          <DateField v-model="from" label="開始日期" :max="to" />
          <span class="px-0.5 text-muted">–</span>
          <DateField v-model="to" label="結束日期" :min="from" />
          <button
            v-if="from || to"
            type="button"
            aria-label="清除日期"
            class="grid size-5 shrink-0 place-items-center rounded-full text-muted transition hover:bg-surface-2 hover:text-fg"
            @click="clearDates"
          >✕</button>
        </div>
      </div>
      <SubscribeButton kind="acg" />
    </div>

    <!-- filters -->
    <div class="mb-3 -mx-4 flex gap-2 overflow-x-auto px-4 pb-1 text-sm no-scrollbar md:mx-0 md:flex-wrap md:px-0">
      <button
        v-for="k in [{ key: null, label: '全部', icon: '' }, ...KINDS]"
        :key="String(k.key)"
        type="button"
        :aria-pressed="kind === k.key"
        class="flex shrink-0 items-center gap-1.5 rounded-full border px-3.5 py-1.5 transition"
        :class="kind === k.key ? 'border-accent bg-accent font-medium text-on-accent' : 'border-line bg-surface text-muted hover:border-accent hover:text-accent'"
        @click="kind = k.key"
      ><Icon v-if="k.icon" :d="k.icon" :size="15" />{{ k.label }}</button>
    </div>
    <div class="mb-6 flex flex-wrap items-center gap-2 text-sm">
      <div class="flex rounded-full border border-line bg-surface p-0.5" role="radiogroup" aria-label="地區">
        <button
          v-for="r in [{ key: 'all', label: '全部地區' }, { key: 'tw', label: '台灣' }, { key: 'jp', label: '日本' }] as const"
          :key="r.key"
          type="button"
          role="radio"
          :aria-checked="region === r.key"
          class="rounded-full px-3 py-1 transition"
          :class="region === r.key ? 'bg-surface-2 font-medium text-fg' : 'text-muted hover:text-fg'"
          @click="region = r.key"
        >{{ r.label }}</button>
      </div>
      <button
        type="button"
        :aria-pressed="trackedOnly"
        class="flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 transition"
        :class="trackedOnly ? 'border-accent bg-accent-soft text-accent' : 'border-line bg-surface text-muted hover:text-fg'"
        @click="trackedOnly = !trackedOnly"
      ><Icon :d="bell" :size="15" :filled="trackedOnly" />只看追蹤</button>
      <p class="w-full text-xs text-muted md:ml-auto md:w-auto">按鈴鐺追蹤，開賣、開始的前一天寄提醒信（要先訂閱 email）</p>
    </div>

    <p v-if="trackError" role="alert" class="mb-3 text-sm text-today">{{ trackError }}</p>

    <StateMessage
      :loading="loading && !data"
      :error="error"
      :empty="!!data && !groups.length"
      :empty-text="pastLoading ? '正在搜尋過去的項目…' : searching ? '找不到符合的項目（包含已結束的）。' : '目前沒有符合條件的項目。'"
      @retry="load"
    />

    <section v-for="g in groups" :key="g.label" class="mb-10">
      <header class="mb-4 flex items-baseline gap-3">
        <h2 class="font-serif text-xl font-black" :class="g.label.startsWith('進行中') && 'text-today'">{{ g.label }}</h2>
        <span class="text-sm text-muted tabular-nums">{{ g.items.length }} 項</span>
        <span aria-hidden="true" class="h-px flex-1 self-center bg-line" />
      </header>

      <ul class="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
        <li
          v-for="e in g.items"
          :key="e.key"
          class="group flex flex-col overflow-hidden rounded-xl bg-surface shadow-[0_1px_0_var(--border)] ring-1 transition hover:-translate-y-0.5 hover:shadow-lg"
          :class="[
            e.item.is_tracked ? 'ring-2 ring-accent' : 'ring-line',
            e.item.status === 'cancelled' && 'opacity-60',
          ]"
        >
          <!-- the picture leads: blurred copy fills the frame, the whole picture sits on top uncropped -->
          <div class="relative aspect-[4/3] overflow-hidden bg-surface-2">
            <template v-if="e.item.image_url && !broken.has(e.item.id)">
              <img
                :src="e.item.image_url"
                alt=""
                aria-hidden="true"
                referrerpolicy="no-referrer"
                class="absolute inset-0 size-full scale-110 object-cover opacity-60 blur-xl"
              />
              <component
                :is="linkOf(e.item) ? 'a' : 'div'"
                :href="linkOf(e.item) || undefined"
                target="_blank"
                rel="noopener noreferrer"
                class="absolute inset-0"
                tabindex="-1"
              >
                <img
                  :src="e.item.image_url"
                  :alt="`${e.item.title} 宣傳圖`"
                  loading="lazy"
                  decoding="async"
                  referrerpolicy="no-referrer"
                  class="relative size-full object-contain transition duration-300 group-hover:scale-[1.03]"
                  :class="e.item.status === 'cancelled' && 'grayscale'"
                  @error="broken.add(e.item.id)"
                />
              </component>
              <ImageCredit :url="e.item.image_url" />
            </template>
            <component
              :is="linkOf(e.item) ? 'a' : 'div'"
              v-else
              :href="linkOf(e.item) || undefined"
              target="_blank"
              rel="noopener noreferrer"
              tabindex="-1"
              class="flex size-full items-center justify-center text-muted/40 transition-colors hover:text-accent/60"
            >
              <Icon :d="KIND_ICON[e.item.kind]" :size="64" class="transition duration-300 group-hover:scale-105" />
            </component>

            <!-- date tag, like a torn-off calendar corner -->
            <div
              class="absolute top-3 left-3 flex min-w-14 flex-col items-center overflow-hidden rounded-md bg-surface text-center shadow-md"
            >
              <span
                class="w-full px-2 py-0.5 text-[11px] font-semibold text-white"
                :class="e.sale || g.label.startsWith('進行中') ? 'bg-today' : 'bg-[var(--binding)]'"
              >{{ e.sale ? '開賣' : stub(e).month }}</span>
              <span
                class="px-2 pt-0.5 font-serif leading-none font-black tabular-nums"
                :class="[stub(e).day === '未定' ? 'text-base' : 'text-[1.75rem]', (e.sale || g.label.startsWith('進行中')) && 'text-today']"
              >{{ stub(e).day }}</span>
              <span class="px-2 pb-1 text-[10px] text-muted">{{ e.sale ? `${stub(e).month}・${stub(e).foot}` : stub(e).foot || ' ' }}</span>
            </div>

            <button
              v-if="!isPast(e.item) && e.item.status !== 'cancelled'"
              type="button"
              :disabled="busy === e.item.id"
              :aria-pressed="e.item.is_tracked"
              :aria-label="e.item.is_tracked ? `取消追蹤 ${e.item.title}` : `追蹤 ${e.item.title}`"
              :title="e.item.is_tracked ? '取消追蹤' : '追蹤：前一天寄提醒信'"
              class="absolute top-3 right-3 flex size-10 items-center justify-center rounded-full shadow-md transition disabled:opacity-50"
              :class="e.item.is_tracked ? 'bg-accent text-on-accent' : 'bg-surface/90 text-muted backdrop-blur hover:text-accent'"
              @click="toggleTrack(e.item)"
            ><Icon :d="bell" :size="18" :filled="e.item.is_tracked" /></button>

            <span
              v-if="e.item.status !== 'scheduled'"
              class="absolute bottom-3 left-3 rounded bg-today px-2 py-0.5 text-xs font-semibold text-white shadow"
            >{{ e.item.status === 'delayed' ? '延期' : '取消' }}</span>
          </div>

          <div class="flex flex-1 flex-col p-4">
            <div class="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted">
              <span class="flex items-center gap-1 font-medium text-fg"><Icon :d="KIND_ICON[e.item.kind]" :size="14" />{{ KIND_LABEL[e.item.kind] }}</span>
              <span v-if="e.item.region === 'jp'">日本</span>
              <span v-if="e.item.related_tracked" class="font-medium text-accent">你追蹤的動畫</span>
            </div>

            <h3 class="mt-1.5 font-serif text-[17px] leading-snug font-semibold" :class="e.item.status === 'cancelled' && 'line-through'">
              <a
                v-if="linkOf(e.item)"
                :href="linkOf(e.item)"
                target="_blank"
                rel="noopener noreferrer"
                class="transition-colors hover:text-accent"
              >{{ e.item.title }}</a>
              <template v-else>{{ e.item.title }}</template>
            </h3>

            <p v-if="e.sale" class="mt-1 text-sm text-muted">
              {{ [e.item.sale_note, `${KIND_LABEL[e.item.kind]}日期 ${dateText(e.item)}`, e.item.location].filter(Boolean).join('｜') }}
            </p>
            <template v-else>
              <p v-if="meta(e.item)" class="mt-1 text-sm text-muted">{{ meta(e.item) }}</p>
              <p v-if="e.item.summary" class="mt-2 line-clamp-4 text-sm leading-relaxed" :title="e.item.summary">{{ e.item.summary }}</p>
            </template>

            <p v-if="e.item.url || e.item.sources.length" class="mt-auto pt-3 text-xs text-muted">
              <template v-if="e.item.url">官網：{{ host(e.item.url) }}</template>
              <template v-if="e.item.url && e.item.sources.length">　</template>
              <template v-if="e.item.sources.length">來源：<template v-for="(s, j) in e.item.sources" :key="s.url"><span v-if="j">、</span><a
                :href="s.url"
                target="_blank"
                rel="noopener noreferrer"
                class="underline-offset-4 hover:text-accent hover:underline"
              >{{ s.name }}</a>（{{ host(s.url) }}）</template></template>
            </p>
            <div class="flex flex-wrap gap-2 empty:hidden" :class="!(e.item.url || e.item.sources.length) && 'mt-auto'">
              <AdminButton
                v-if="e.item.image_url"
                class="mt-2"
                label="移除圖片"
                :confirm="`移除「${e.item.title}」的宣傳圖？`"
                :action="() => api.removeAcgImage(e.item.id)"
                @done="e.item.image_url = null"
              />
              <AdminButton
                class="mt-2"
                label="移除項目"
                :confirm="`移除「${e.item.title}」？項目和所有人的追蹤都會刪除。`"
                :action="() => api.removeAcg(e.item.id)"
                @done="dropItem(e.item.id)"
              />
            </div>
          </div>
        </li>
      </ul>
    </section>
    <BackToTop />
  </div>
</template>
