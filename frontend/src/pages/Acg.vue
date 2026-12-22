<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import type { AcgItem, AcgKind, AcgList } from '../api/types'
import Icon from '../components/Icon.vue'
import StateMessage from '../components/StateMessage.vue'
import SubscribeButton from '../components/SubscribeButton.vue'
import { formatShort, mondayIndex, WEEKDAYS } from '../utils/date'

const KINDS: { key: AcgKind; label: string }[] = [
  { key: 'movie', label: '電影' },
  { key: 'game', label: '遊戲' },
  { key: 'book', label: '書' },
  { key: 'event', label: '活動' },
  { key: 'concert', label: '演唱會' },
  { key: 'goods', label: '周邊' },
]
const KIND_LABEL = Object.fromEntries(KINDS.map((k) => [k.key, k.label])) as Record<AcgKind, string>

const route = useRoute()
const router = useRouter()
const past = computed(() => route.query.view === 'past')
const setPast = (on: boolean) => router.replace({ query: { ...route.query, view: on ? 'past' : undefined } })

const data = ref<AcgList | null>(null)
const loading = ref(true)
const error = ref<string | null>(null)
async function load() {
  loading.value = true
  error.value = null
  try {
    data.value = await api.acg(past.value)
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    loading.value = false
  }
}
load()
watch(past, load)

const kind = ref<AcgKind | null>(null)
const region = ref<'all' | 'tw' | 'jp'>('all')
const trackedOnly = ref(false)

const filtered = computed(() =>
  (data.value?.items ?? []).filter(
    (i) =>
      (!kind.value || i.kind === kind.value) &&
      (region.value === 'all' || i.region === region.value) &&
      (!trackedOnly.value || i.is_tracked),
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
    out.push({ key: `${i.id}`, item: i, sale: false, date: i.starts_on })
    if (!past.value && i.sale_on && i.sale_on >= today && i.status !== 'cancelled')
      out.push({ key: `${i.id}-sale`, item: i, sale: true, date: i.sale_on })
  }
  if (!past.value)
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
    if (past.value) label = s ? `${s.slice(0, 4)} 年 ${Number(s.slice(5, 7))} 月` : '日期未定'
    else if (!s) label = '日期未定'
    else if (s < today && !e.sale && !e.item.ends_on) label = RECENT
    else if (s <= today) label = '進行中・今天'
    else if (s <= endOfWeek) label = '本週'
    else if (s <= endOfNext) label = '下週'
    else label = `${s.slice(0, 4)} 年 ${Number(s.slice(5, 7))} 月`
    put(label, e)
  }
  const rank = (l: string) => (FIXED.includes(l) ? FIXED.indexOf(l) : l === '日期未定' ? 99 : 10)
  return [...map.entries()]
    .map(([label, items]) => ({ label, items }))
    .sort((a, b) => rank(a.label) - rank(b.label))
})

function dateText(i: AcgItem) {
  if (!i.starts_on) return i.date_note || '未定'
  const start = formatShort(i.starts_on)
  if (i.ends_on && i.ends_on !== i.starts_on) return `${start}–${formatShort(i.ends_on)}`
  return start
}

function weekday(i: AcgItem) {
  if (!i.starts_on || (i.ends_on && i.ends_on !== i.starts_on)) return ''
  return WEEKDAYS[mondayIndex(i.starts_on)]
}

function saleText(i: AcgItem) {
  return i.sale_on ? `售票 ${formatShort(i.sale_on)}${i.sale_note ? ` ${i.sale_note}` : ''}` : ''
}

function meta(i: AcgItem) {
  return [saleText(i), i.location, i.platforms.join(' / '), i.related && `《${i.related}》`, i.starts_on && i.date_note]
    .filter(Boolean)
    .join('｜')
}

// Images that failed to load are hidden instead of showing a broken icon.
const broken = reactive(new Set<number>())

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

const bell = 'M6 16V11a6 6 0 0 1 12 0v5l2 2H4l2-2ZM10 20a2 2 0 0 0 4 0'
</script>

<template>
  <div class="max-w-[48rem]">
    <div class="mb-4 flex flex-wrap items-center gap-3 md:mb-6">
      <h1 class="font-serif text-2xl font-semibold md:text-3xl">ACG 新品與活動</h1>
      <div class="flex rounded-full border border-line bg-surface p-0.5 text-sm" role="tablist">
        <button
          v-for="v in [false, true]"
          :key="String(v)"
          type="button"
          role="tab"
          :aria-selected="past === v"
          class="rounded-full px-3.5 py-1 transition"
          :class="past === v ? 'bg-accent font-medium text-on-accent' : 'text-muted hover:text-fg'"
          @click="setPast(v)"
        >{{ v ? '過去' : '即將到來' }}</button>
      </div>
      <SubscribeButton kind="acg" />
    </div>

    <div class="mb-5 flex flex-wrap items-center gap-2 text-sm">
      <button
        v-for="k in [{ key: null, label: '全部' }, ...KINDS]"
        :key="String(k.key)"
        type="button"
        :aria-pressed="kind === k.key"
        class="rounded-full border px-3 py-1 transition"
        :class="kind === k.key ? 'border-accent bg-accent-soft text-accent' : 'border-line text-muted hover:text-fg'"
        @click="kind = k.key"
      >{{ k.label }}</button>
      <label class="sr-only" for="acg-region">地區</label>
      <select
        id="acg-region"
        v-model="region"
        class="rounded-full border border-line bg-surface px-3 py-1 text-muted outline-none focus:border-accent"
      >
        <option value="all">全部地區</option>
        <option value="tw">台灣</option>
        <option value="jp">日本</option>
      </select>
      <label class="ml-1 flex cursor-pointer items-center gap-2 text-muted select-none">
        <input v-model="trackedOnly" type="checkbox" class="size-4 accent-[var(--accent)]" />
        只看追蹤
      </label>
    </div>

    <p class="mb-4 text-sm leading-relaxed text-muted">
      按「追蹤」的項目，在開賣、開始或發售的前一天（多天的活動還有最後一天的前一天）會寄提醒信給你，要先按上方的「訂閱 email」。
    </p>
    <p v-if="trackError" role="alert" class="mb-3 text-sm text-today">{{ trackError }}</p>

    <StateMessage
      :loading="loading && !data"
      @retry="load"
      :error="error"
      :empty="!!data && !filtered.length"
      :empty-text="past ? '沒有過去的項目。' : '目前沒有符合條件的項目。'"
    />

    <section v-for="g in groups" :key="g.label" class="mb-8">
      <h2 class="mb-2 font-serif text-lg font-semibold" :class="g.label.startsWith('進行中') && 'text-today'">
        {{ g.label }}
      </h2>
      <ul class="divide-y divide-line rounded-lg bg-surface">
        <li
          v-for="{ key, item: i, sale } in g.items"
          :key="key"
          class="flex gap-4 px-4 py-4"
          :class="i.status === 'cancelled' && 'opacity-60'"
        >
          <div class="w-16 shrink-0 pt-0.5 text-center md:w-20">
            <div class="font-serif text-[15px] font-semibold tabular-nums leading-tight">
              {{ sale ? formatShort(i.sale_on!) : dateText(i) }}
            </div>
            <div class="mt-0.5 text-xs text-muted">{{ sale ? WEEKDAYS[mondayIndex(i.sale_on!)] : weekday(i) }}</div>
          </div>

          <div class="min-w-0 flex-1">
            <div class="flex flex-wrap items-center gap-1.5 text-xs">
              <span v-if="sale" class="rounded-full bg-today-soft px-2 py-0.5 font-medium text-today">開賣</span>
              <span class="rounded-full bg-surface-2 px-2 py-0.5">{{ KIND_LABEL[i.kind] }}</span>
              <span v-if="i.region === 'jp'" class="rounded-full border border-line px-2 py-0.5 text-muted">日本</span>
              <span v-if="i.status === 'delayed'" class="rounded-full bg-today-soft px-2 py-0.5 text-today">延期</span>
              <span v-if="i.status === 'cancelled'" class="rounded-full bg-today-soft px-2 py-0.5 text-today">取消</span>
              <span v-if="i.related_tracked" class="rounded-full bg-accent-soft px-2 py-0.5 text-accent">你追蹤的動畫</span>
            </div>
            <h3 class="mt-1.5 text-[16px] font-semibold leading-snug" :class="i.status === 'cancelled' && 'line-through'">
              <a v-if="i.url" :href="i.url" target="_blank" rel="noopener noreferrer" class="hover:text-accent">{{ i.title }}</a>
              <template v-else>{{ i.title }}</template>
            </h3>
            <p v-if="i.url" class="mt-0.5 text-xs text-muted">官網：{{ host(i.url) }}</p>
            <p v-if="sale" class="mt-1 text-sm text-muted">
              {{ [i.sale_note, `${KIND_LABEL[i.kind]}日期 ${dateText(i)}`, i.location].filter(Boolean).join('｜') }}
            </p>
            <template v-else>
            <p v-if="meta(i)" class="mt-1 text-sm text-muted">{{ meta(i) }}</p>
            <img
              v-if="i.image_url && !broken.has(i.id)"
              :src="i.image_url"
              :alt="`${i.title} 宣傳圖`"
              loading="lazy"
              decoding="async"
              referrerpolicy="no-referrer"
              class="mt-2.5 max-h-72 w-full rounded-md bg-surface-2 object-contain sm:max-w-sm"
              @error="broken.add(i.id)"
            />
            <p v-if="i.summary" class="mt-1.5 text-sm leading-relaxed">{{ i.summary }}</p>
            <p v-if="i.sources.length" class="mt-1.5 text-xs text-muted">
              來源：<template v-for="(s, j) in i.sources" :key="s.url"><span v-if="j">、</span><a
                :href="s.url"
                target="_blank"
                rel="noopener noreferrer"
                class="underline-offset-4 hover:text-accent hover:underline"
              >{{ s.name }}</a>（{{ host(s.url) }}）</template>
            </p>
            </template>
          </div>

          <button
            v-if="!past && i.status !== 'cancelled'"
            type="button"
            :disabled="busy === i.id"
            :aria-pressed="i.is_tracked"
            :title="i.is_tracked ? '取消追蹤' : '追蹤：前一天寄提醒信'"
            class="flex h-fit shrink-0 items-center gap-1 rounded-full border px-3 py-1 text-sm transition disabled:opacity-50"
            :class="i.is_tracked ? 'border-accent bg-accent-soft text-accent' : 'border-line text-muted hover:border-accent hover:text-accent'"
            @click="toggleTrack(i)"
          >
            <Icon :d="bell" :size="15" />
            <span class="hidden sm:inline">{{ i.is_tracked ? '已追蹤' : '追蹤' }}</span>
          </button>
        </li>
      </ul>
    </section>
  </div>
</template>
