<script setup lang="ts">
import { computed } from 'vue'
import {
  close,
  nextArticle,
  nextParagraph,
  prevArticle,
  prevParagraph,
  setContinuous,
  setRate,
  speech,
  SPEEDS,
  toggle,
} from '../composables/useSpeech'
import Icon from './Icon.vue'

const icons = {
  play: 'M7 4.5v15l12.5-7.5z',
  pause: 'M8 5v14M16 5v14',
  prevArticle: 'M6 5v14M19 6l-10 6 10 6z',
  nextArticle: 'M18 5v14M5 6l10 6-10 6z',
  rewind: 'M11 6l-8 6 8 6zM21 6l-8 6 8 6z',
  forward: 'M13 6l8 6-8 6zM3 6l8 6-8 6z',
  close: 'M6 6l12 12M18 6 6 18',
}

const leftButtons = computed(() => [
  { label: '上一篇', icon: icons.prevArticle, action: prevArticle, disabled: !speech.article?.prev_id || speech.loadingNext },
  { label: '倒轉（上一段）', icon: icons.rewind, action: prevParagraph, disabled: false },
])
const rightButtons = computed(() => [
  { label: '快轉（下一段）', icon: icons.forward, action: nextParagraph, disabled: false },
  { label: '下一篇', icon: icons.nextArticle, action: nextArticle, disabled: !speech.article?.next_id || speech.loadingNext },
])
</script>

<template>
  <div
    v-if="speech.active && speech.article"
    class="fixed inset-x-2 bottom-[calc(4rem+env(safe-area-inset-bottom))] z-40 rounded-xl border border-line bg-surface/95 p-3 shadow-[0_8px_30px_-12px_rgb(30_36_48/0.35)] backdrop-blur md:inset-x-auto md:bottom-5 md:left-1/2 md:w-[min(44rem,calc(100%-2rem))] md:-translate-x-1/2"
    role="region"
    aria-label="朗讀播放器"
  >
    <div class="mb-2 flex items-center gap-2">
      <RouterLink
        :to="`/news/${speech.article.id}`"
        class="min-w-0 flex-1 truncate text-sm font-medium hover:text-accent"
      >{{ speech.loadingNext ? '載入中…' : speech.article.title }}</RouterLink>
      <span class="shrink-0 text-xs tabular-nums text-muted">
        段落 {{ Math.min(speech.seg + 1, speech.segments.length) }}/{{ speech.segments.length }}
      </span>
      <button
        type="button"
        class="grid size-7 shrink-0 place-items-center rounded-full text-muted hover:bg-surface-2"
        aria-label="關閉朗讀"
        @click="close"
      ><Icon :d="icons.close" :size="16" /></button>
    </div>

    <p v-if="speech.voiceName" class="-mt-1 mb-2 truncate text-[11px] text-muted">語音：{{ speech.voiceName }}</p>

    <p v-if="speech.error" class="mb-2 rounded-lg bg-surface-2 px-3 py-2 text-xs text-fg">{{ speech.error }}</p>

    <div class="flex flex-wrap items-center gap-x-2 gap-y-2">
      <div class="flex items-center gap-0.5 sm:gap-1">
        <button
          v-for="b in leftButtons"
          :key="b.label"
          type="button"
          class="grid size-9 place-items-center rounded-full hover:bg-surface-2 disabled:opacity-30 disabled:hover:bg-transparent sm:size-10"
          :aria-label="b.label"
          :title="b.label"
          :disabled="b.disabled"
          @click="b.action"
        ><Icon :d="b.icon" :size="18" filled /></button>
        <button
          type="button"
          class="mx-0.5 grid size-11 place-items-center rounded-full bg-accent text-on-accent"
          :aria-label="speech.playing ? '暫停' : '播放'"
          @click="toggle"
        >
          <Icon :d="speech.playing ? icons.pause : icons.play" :size="22" :filled="!speech.playing" />
        </button>
        <button
          v-for="b in rightButtons"
          :key="b.label"
          type="button"
          class="grid size-9 place-items-center rounded-full hover:bg-surface-2 disabled:opacity-30 disabled:hover:bg-transparent sm:size-10"
          :aria-label="b.label"
          :title="b.label"
          :disabled="b.disabled"
          @click="b.action"
        ><Icon :d="b.icon" :size="18" filled /></button>
      </div>

      <div class="ml-auto flex items-center gap-2">
        <label class="flex items-center gap-1 text-sm text-muted">
          <span class="sr-only">速度</span>
          <select
            :value="speech.rate"
            class="rounded-lg border border-line bg-surface px-2 py-1.5 text-sm text-fg"
            @change="setRate(Number(($event.target as HTMLSelectElement).value))"
          >
            <option v-for="s in SPEEDS" :key="s" :value="s">{{ s }}x</option>
          </select>
        </label>
        <button
          type="button"
          class="rounded-full border px-3 py-1.5 text-xs font-medium transition"
          :class="speech.continuous ? 'border-accent bg-accent-soft text-accent' : 'border-line text-muted'"
          :aria-pressed="speech.continuous"
          @click="setContinuous(!speech.continuous)"
        >連續播放</button>
      </div>
    </div>
  </div>
</template>
