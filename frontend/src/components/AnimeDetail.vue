<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { api } from '../api/client'
import type { AnimeDetail } from '../api/types'
import { formatEpisode, formatLong, WEEKDAYS } from '../utils/date'
import AdminButton from './AdminButton.vue'
import Icon from './Icon.vue'
import ImageCredit from './ImageCredit.vue'
import StarRating from './StarRating.vue'

const props = defineProps<{ id: number }>()
const emit = defineEmits<{ close: []; changed: [] }>()

const anime = ref<AnimeDetail | null>(null)
const error = ref<string | null>(null)
const saving = ref(false)
const imageBroken = ref(false)

async function load() {
  anime.value = null
  imageBroken.value = false
  error.value = null
  try {
    anime.value = await api.anime(props.id)
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  }
}

async function toggleTrack() {
  if (!anime.value) return
  saving.value = true
  try {
    anime.value = await api.track(anime.value.id, !anime.value.is_tracked)
    emit('changed')
  } finally {
    saving.value = false
  }
}

const savingRating = ref(false)
async function rate(value: number | null) {
  if (!anime.value) return
  const previous = anime.value.rating
  anime.value.rating = value
  savingRating.value = true
  try {
    anime.value = await api.rate(anime.value.id, value)
    emit('changed')
  } catch {
    if (anime.value) anime.value.rating = previous
  } finally {
    savingRating.value = false
  }
}

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') emit('close')
}

watch(() => props.id, load, { immediate: true })
onMounted(() => {
  document.addEventListener('keydown', onKey)
  document.body.style.overflow = 'hidden'
})
onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKey)
  document.body.style.overflow = ''
})

const bookmark = 'M6 4h12v16l-6-4-6 4V4Z'
const check = 'M5 12.5 10 17l9-10'
const play = 'M8 5v14l11-7L8 5Z'
const out = 'M14 4h6v6M20 4l-9 9M18 14v5H5V6h5'
const close = 'M6 6l12 12M18 6 6 18'
</script>

<template>
  <div class="fixed inset-0 z-50 flex items-end justify-center bg-black/50 backdrop-blur-[2px] md:items-center md:p-6" @click.self="emit('close')">
    <div
      role="dialog"
      aria-modal="true"
      :aria-label="anime?.title ?? '作品資訊'"
      class="flex max-h-[90dvh] w-full flex-col overflow-hidden rounded-t-2xl bg-surface shadow-2xl md:max-w-xl md:rounded-xl"
    >
      <!-- binding strip, like the top of a calendar page: which weekday this show belongs to -->
      <div class="flex shrink-0 items-center gap-3 bg-[var(--binding)] px-5 py-2.5 text-white md:px-7">
        <span class="h-1 w-10 rounded-full bg-white/40 md:hidden" aria-hidden="true" />
        <span class="text-sm font-medium tracking-wide">{{ anime ? `每${WEEKDAYS[anime.weekday]}更新` : '作品資訊' }}</span>
        <button
          type="button"
          class="ml-auto grid size-8 place-items-center rounded-full text-white/80 transition hover:bg-white/15 hover:text-white"
          aria-label="關閉"
          @click="emit('close')"
        ><Icon :d="close" :size="18" /></button>
      </div>

      <div class="overflow-y-auto px-5 pt-5 pb-[calc(1.5rem+env(safe-area-inset-bottom))] md:px-7 md:pt-6 md:pb-7">
        <p v-if="error" class="py-6 text-sm text-muted">無法載入（{{ error }}）</p>

        <div v-else-if="!anime" class="animate-pulse space-y-4 py-1" aria-label="載入中">
          <div class="h-7 w-3/4 rounded bg-surface-2" />
          <div class="grid grid-cols-3 gap-2"><div v-for="n in 3" :key="n" class="h-16 rounded-lg bg-surface-2" /></div>
          <div class="h-11 rounded-full bg-surface-2" />
          <div class="space-y-2"><div v-for="n in 4" :key="n" class="h-4 rounded bg-surface-2" /></div>
        </div>

        <template v-else>
          <!-- key visual, shown whole over a blurred copy of itself -->
          <div v-if="anime.image_url && !imageBroken" class="relative -mx-5 -mt-5 mb-5 h-56 overflow-hidden bg-surface-2 md:-mx-7 md:-mt-6 md:h-64">
            <img :src="anime.image_url" alt="" aria-hidden="true" referrerpolicy="no-referrer" class="absolute inset-0 size-full scale-110 object-cover opacity-60 blur-xl" />
            <img
              :src="anime.image_url"
              :alt="`${anime.title} 宣傳圖`"
              referrerpolicy="no-referrer"
              class="relative size-full object-contain"
              @error="imageBroken = true"
            />
            <ImageCredit :url="anime.image_url" />
            <AdminButton
              class="absolute top-2 left-2"
              label="移除圖片"
              :confirm="`移除「${anime.title}」的宣傳圖？`"
              :action="() => api.removeAnimeImage(anime!.id)"
              @done="load(); emit('changed')"
            />
          </div>
          <h2 class="font-serif text-2xl leading-snug font-bold">{{ anime.title }}</h2>

          <dl class="mt-4 grid grid-cols-3 divide-x divide-line rounded-lg bg-surface-2/60 text-center">
            <div class="px-2 py-3">
              <dt class="text-xs text-muted">最新</dt>
              <dd class="mt-1 font-serif text-lg leading-tight font-bold text-accent">
                {{ formatEpisode(anime.latest_episode) || '—' }}
              </dd>
            </div>
            <div class="px-2 py-3">
              <dt class="text-xs text-muted">最後更新</dt>
              <dd class="mt-1 text-sm leading-tight font-medium">{{ formatLong(anime.last_updated_date) }}</dd>
            </div>
            <div class="px-2 py-3">
              <dt class="text-xs text-muted">開播</dt>
              <dd class="mt-1 text-sm leading-tight font-medium">{{ anime.start_season }}</dd>
              <dd v-if="anime.premiere_date" class="mt-0.5 text-[11px] text-muted">首播 {{ formatLong(anime.premiere_date) }}</dd>
            </div>
          </dl>

          <!-- your part: follow it and rate it -->
          <div class="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center">
            <button
              type="button"
              class="flex flex-1 items-center justify-center gap-2 rounded-full py-2.5 text-sm font-semibold transition disabled:opacity-60"
              :class="anime.is_tracked ? 'bg-accent text-on-accent hover:opacity-90' : 'border-2 border-accent text-accent hover:bg-accent-soft'"
              :disabled="saving"
              :aria-pressed="anime.is_tracked"
              @click="toggleTrack"
            >
              <Icon :d="anime.is_tracked ? check : bookmark" :size="17" />
              {{ anime.is_tracked ? '追蹤中（點擊取消）' : '追蹤這部作品' }}
            </button>
            <div class="flex justify-center sm:justify-start">
              <StarRating :model-value="anime.rating" :disabled="savingRating" @update:model-value="rate" />
            </div>
          </div>

          <!-- everyone's ratings together -->
          <p class="mt-3 flex items-center justify-center gap-2 text-sm text-muted sm:justify-end">
            <template v-if="anime.avg_rating !== null">
              所有使用者平均
              <strong class="font-serif text-base text-fg tabular-nums">{{ anime.avg_rating.toFixed(1) }}</strong>
              <span class="tabular-nums">（{{ anime.rating_count }} 人評分）</span>
            </template>
            <template v-else>還沒有人評分</template>
          </p>

          <section class="mt-6">
            <h3 class="mb-2 flex items-center gap-3 text-sm font-semibold text-muted">
              作品簡介<span aria-hidden="true" class="h-px flex-1 bg-line" />
              <AdminButton
                v-if="anime.synopsis"
                label="移除簡介"
                :confirm="`移除「${anime.title}」的簡介？`"
                :action="() => api.removeAnimeSynopsis(anime!.id)"
                @done="load()"
              />
            </h3>
            <p class="whitespace-pre-line text-[15.5px] leading-[1.85]">{{ anime.synopsis || '（無簡介）' }}</p>
          </section>

          <section class="mt-6">
            <h3 class="mb-2 flex items-center gap-3 text-sm font-semibold text-muted">
              台灣觀看平台<span aria-hidden="true" class="h-px flex-1 bg-line" />
            </h3>
            <div v-if="anime.platforms.length" class="grid grid-cols-1 gap-2 sm:grid-cols-2">
              <component
                :is="p.url ? 'a' : 'div'"
                v-for="p in anime.platforms"
                :key="p.name"
                v-bind="p.url ? { href: p.url, target: '_blank', rel: 'noopener noreferrer' } : {}"
                class="group flex items-center gap-3 rounded-lg px-3.5 py-2.5 transition"
                :class="p.url
                  ? 'border border-accent/40 bg-accent-soft/60 hover:border-accent hover:bg-accent-soft'
                  : 'border border-dashed border-line'"
              >
                <!-- with a link: solid blue play button; without: grey outline -->
                <span
                  class="grid size-8 shrink-0 place-items-center rounded-full"
                  :class="p.url ? 'bg-accent text-on-accent' : 'border border-line text-muted'"
                >
                  <Icon :d="play" :size="14" :filled="!!p.url" />
                </span>
                <span class="min-w-0 flex-1">
                  <span class="block truncate text-sm font-medium" :class="p.url ? 'group-hover:text-accent' : 'text-muted'">{{ p.name }}</span>
                  <span class="block text-xs" :class="p.url ? 'text-accent' : 'text-muted'">{{ p.url ? '前往觀看' : '沒有連結，請自行到平台搜尋' }}</span>
                </span>
                <Icon v-if="p.url" :d="out" :size="15" class="shrink-0 text-accent" />
              </component>
            </div>
            <p v-else class="text-sm text-muted">（無資料）</p>
          </section>

          <a
            v-if="anime.official_url"
            :href="anime.official_url"
            target="_blank"
            rel="noopener noreferrer"
            class="mt-6 inline-flex items-center gap-1.5 text-sm font-medium text-accent hover:underline hover:underline-offset-4"
          >官方網站<Icon :d="out" :size="14" /></a>
        </template>
      </div>
    </div>
  </div>
</template>
