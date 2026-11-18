<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { isCurrent, speech, start } from '../composables/useSpeech'
import type { Segment } from '../utils/segments'

const props = defineProps<{ articleId: number; segment: Segment; index: number }>()

const spans = ref<HTMLElement[]>([])
const readingThis = computed(() => speech.active && speech.article?.id === props.articleId)

watch(
  () => (readingThis.value && speech.seg === props.index ? speech.sent : -1),
  async (i) => {
    if (i < 0) return
    await nextTick()
    spans.value[i]?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
  },
)

function jump(i: number) {
  if (readingThis.value && speech.article) start(speech.article, props.index, i)
}
</script>

<template>
  <span
    v-for="(s, i) in segment.sentences"
    :key="i"
    ref="spans"
    class="scroll-mt-24 scroll-mb-48 rounded transition-colors"
    :class="[
      isCurrent(articleId, index, i) && 'bg-accent-soft text-accent box-decoration-clone',
      readingThis && 'cursor-pointer',
    ]"
    @click="jump(i)"
  >{{ s.display }}</span>
</template>
