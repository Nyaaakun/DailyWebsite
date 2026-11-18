<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import type { Slide } from '../api/types'
import { featureByKey } from '../features'
import { formatLong } from '../utils/date'
import Icon from './Icon.vue'

const props = defineProps<{ slides: Slide[] }>()

const track = ref<HTMLElement>()
const active = ref(0)
const paused = ref(false)
let timer: number | undefined

function go(i: number) {
  const el = track.value
  if (!el || !props.slides.length) return
  const n = (i + props.slides.length) % props.slides.length
  el.scrollTo({ left: n * el.clientWidth, behavior: 'smooth' })
}

function onScroll() {
  const el = track.value
  if (el) active.value = Math.round(el.scrollLeft / el.clientWidth)
}

onMounted(() => {
  timer = window.setInterval(() => {
    if (!paused.value && props.slides.length > 1) go(active.value + 1)
  }, 5000)
})
onBeforeUnmount(() => clearInterval(timer))
</script>

<template>
  <section
    class="relative"
    @mouseenter="paused = true"
    @mouseleave="paused = false"
    @touchstart.passive="paused = true"
  >
    <div
      ref="track"
      class="no-scrollbar flex snap-x snap-mandatory overflow-x-auto rounded-2xl"
      @scroll.passive="onScroll"
    >
      <RouterLink
        v-for="(s, i) in slides"
        :key="i"
        :to="s.link"
        class="flex w-full shrink-0 snap-start flex-col overflow-hidden rounded-2xl border border-line bg-surface sm:flex-row"
      >
        <div class="relative h-36 shrink-0 sm:h-auto sm:w-2/5">
          <img v-if="s.image_url" :src="s.image_url" alt="" class="absolute inset-0 size-full object-cover" />
          <div
            v-else
            class="absolute inset-0 grid place-items-center bg-accent-soft text-accent"
          >
            <Icon :d="featureByKey(s.feature)?.icon ?? ''" :size="56" />
          </div>
        </div>
        <div class="flex min-h-44 flex-1 flex-col gap-3 p-5 sm:min-h-56 sm:p-7">
          <div class="flex items-center gap-2 text-xs text-muted">
            <span class="rounded-full bg-accent-soft px-2 py-0.5 font-medium text-accent">
              {{ featureByKey(s.feature)?.label }}
            </span>
            {{ formatLong(s.date) }}
          </div>
          <h2 class="text-xl font-bold sm:text-2xl">{{ s.heading }}</h2>
          <ul class="space-y-1.5 text-sm">
            <li v-for="(line, j) in s.lines" :key="j" class="truncate">· {{ line }}</li>
          </ul>
        </div>
      </RouterLink>
    </div>

    <div v-if="slides.length > 1" class="mt-3 flex items-center justify-center gap-2">
      <button
        v-for="(_, i) in slides"
        :key="i"
        type="button"
        class="h-1.5 rounded-full transition-all"
        :class="i === active ? 'w-6 bg-accent' : 'w-1.5 bg-line'"
        :aria-label="`第 ${i + 1} 張`"
        @click="go(i)"
      />
    </div>
  </section>
</template>
