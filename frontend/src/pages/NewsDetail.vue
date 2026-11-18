<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api/client'
import Icon from '../components/Icon.vue'
import SpeakText from '../components/SpeakText.vue'
import StateMessage from '../components/StateMessage.vue'
import { useFetch } from '../composables/useFetch'
import { speech, start } from '../composables/useSpeech'
import { formatLong } from '../utils/date'
import { buildSegments } from '../utils/segments'

const route = useRoute()
const id = computed(() => String(route.params.id))
const { data: a, loading, error } = useFetch(() => api.article(id.value), id)

const segments = computed(() =>
  a.value ? buildSegments(a.value).map((segment, index) => ({ segment, index })) : [],
)
const ofKind = (...kinds: string[]) => segments.value.filter((s) => kinds.includes(s.segment.kind))

const readingThis = computed(() => speech.active && speech.article?.id === a.value?.id)
const speakerIcon = 'M4 9v6h4l5 4V5L8 9H4Zm12.5-.5a5 5 0 0 1 0 7m2.5-10a9 9 0 0 1 0 13'
</script>

<template>
  <article class="mx-auto max-w-3xl">
    <RouterLink to="/news" class="mb-4 inline-block text-sm text-muted hover:text-accent">← 返回新聞列表</RouterLink>
    <StateMessage :loading="loading" :error="error" />

    <template v-if="a">
      <div class="mb-3 flex flex-wrap items-center gap-2 text-xs text-muted">
        <span class="rounded-full bg-accent-soft px-2 py-0.5 font-medium text-accent">
          {{ a.category === 'international' ? '國際新聞' : '科技新聞' }}
        </span>
        {{ formatLong(a.date) }}
        <button
          v-if="speech.supported"
          type="button"
          class="ml-auto flex items-center gap-1.5 rounded-full border border-accent px-3 py-1 text-sm font-medium text-accent hover:bg-accent-soft"
          @click="start(a)"
        >
          <Icon :d="speakerIcon" :size="16" />
          {{ readingThis ? '從頭朗讀' : '朗讀' }}
        </button>
      </div>

      <h1 class="mb-5 text-2xl font-bold leading-snug md:text-3xl">
        <SpeakText v-for="s in ofKind('title')" :key="s.index" :article-id="a.id" :segment="s.segment" :index="s.index" />
      </h1>
      <img v-if="a.image_url" :src="a.image_url" alt="" class="mb-6 w-full rounded-2xl object-cover" />
      <p v-if="a.summary.trim()" class="mb-6 border-l-2 border-accent pl-4 text-muted">{{ a.summary }}</p>

      <section class="mb-8 space-y-4 text-[16px] leading-relaxed">
        <p v-for="s in ofKind('content')" :key="s.index" class="whitespace-pre-line">
          <SpeakText :article-id="a.id" :segment="s.segment" :index="s.index" />
        </p>
      </section>

      <section class="mb-8 rounded-2xl bg-accent-soft p-5 md:p-6">
        <h2 v-for="s in ofKind('analysis-heading')" :key="s.index" class="mb-3 font-bold text-accent">
          <SpeakText :article-id="a.id" :segment="s.segment" :index="s.index" />
        </h2>
        <div class="space-y-3 leading-relaxed">
          <p v-for="s in ofKind('analysis')" :key="s.index" class="whitespace-pre-line">
            <SpeakText :article-id="a.id" :segment="s.segment" :index="s.index" />
          </p>
        </div>
      </section>

      <section class="rounded-2xl border border-line bg-surface p-5">
        <h2 class="mb-2 text-sm font-semibold text-muted">資料來源</h2>
        <ul class="space-y-1.5 text-sm">
          <li v-for="src in a.sources" :key="src.url">
            <a :href="src.url" target="_blank" rel="noopener noreferrer" class="break-all text-accent hover:underline">
              {{ src.name }}
            </a>
          </li>
        </ul>
      </section>
    </template>
  </article>
</template>
