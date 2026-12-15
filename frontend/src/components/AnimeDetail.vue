<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { api } from '../api/client'
import type { AnimeDetail } from '../api/types'
import { formatEpisode, formatLong, WEEKDAYS } from '../utils/date'
import StarRating from './StarRating.vue'

const props = defineProps<{ id: number }>()
const emit = defineEmits<{ close: []; changed: [] }>()

const anime = ref<AnimeDetail | null>(null)
const error = ref<string | null>(null)
const saving = ref(false)

async function load() {
  anime.value = null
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
</script>

<template>
  <div class="fixed inset-0 z-50 flex items-end justify-center bg-black/50 md:items-center md:p-6" @click.self="emit('close')">
    <div
      role="dialog"
      aria-modal="true"
      class="max-h-[88dvh] w-full overflow-y-auto rounded-t-xl bg-surface p-5 pb-[calc(1.25rem+env(safe-area-inset-bottom))] shadow-xl md:max-w-lg md:rounded-xl md:p-7"
    >
      <div class="mx-auto mb-4 h-1 w-10 rounded-full bg-line md:hidden" />
      <div class="mb-4 flex items-start gap-3">
        <h2 class="flex-1 font-serif text-xl leading-snug font-semibold">{{ anime?.title ?? '載入中…' }}</h2>
        <button
          type="button"
          class="grid size-8 shrink-0 place-items-center rounded-full text-muted hover:bg-surface-2"
          aria-label="關閉"
          @click="emit('close')"
        >✕</button>
      </div>

      <p v-if="error" class="text-sm text-muted">無法載入（{{ error }}）</p>

      <template v-if="anime">
        <div class="mb-4 flex flex-wrap gap-x-4 gap-y-1 text-sm text-muted">
          <span>{{ WEEKDAYS[anime.weekday] }}更新</span>
          <span v-if="anime.latest_episode">最新：{{ formatEpisode(anime.latest_episode) }}</span>
          <span>最後更新 {{ formatLong(anime.last_updated_date) }}</span>
          <span>
            {{ anime.start_season }}開播<template v-if="anime.premiere_date">（首播 {{ formatLong(anime.premiere_date) }}）</template>
          </span>
        </div>

        <button
          type="button"
          class="mb-5 w-full rounded-full py-2.5 text-sm font-semibold transition disabled:opacity-60"
          :class="anime.is_tracked ? 'bg-accent text-on-accent' : 'border border-accent text-accent hover:bg-accent-soft'"
          :disabled="saving"
          @click="toggleTrack"
        >
          {{ anime.is_tracked ? '追蹤中（點擊取消）' : '追蹤這部作品' }}
        </button>

        <section class="mb-5">
          <h3 class="mb-1.5 text-sm font-semibold text-muted">作品簡介</h3>
          <div class="mb-2">
            <StarRating :model-value="anime.rating" :disabled="savingRating" @update:model-value="rate" />
          </div>
          <p class="whitespace-pre-line leading-relaxed">{{ anime.synopsis || '（無簡介）' }}</p>
        </section>

        <section class="mb-5">
          <h3 class="mb-1.5 text-sm font-semibold text-muted">台灣觀看平台</h3>
          <div v-if="anime.platforms.length" class="flex flex-wrap gap-2">
            <template v-for="p in anime.platforms" :key="p.name">
              <a
                v-if="p.url"
                :href="p.url"
                target="_blank"
                rel="noopener noreferrer"
                class="rounded-full border border-line px-3 py-1 text-sm hover:border-accent hover:text-accent"
              >{{ p.name }} ↗</a>
              <span v-else class="rounded-full border border-line px-3 py-1 text-sm">{{ p.name }}</span>
            </template>
          </div>
          <p v-else class="text-sm text-muted">（無資料）</p>
        </section>

        <a
          v-if="anime.official_url"
          :href="anime.official_url"
          target="_blank"
          rel="noopener noreferrer"
          class="inline-block text-sm text-accent hover:underline"
        >官方網站 ↗</a>
      </template>
    </div>
  </div>
</template>
