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
const { data: a, loading, error, reload } = useFetch(() => api.article(id.value), id)

const segments = computed(() =>
  a.value ? buildSegments(a.value).map((segment, index) => ({ segment, index })) : [],
)
const ofKind = (...kinds: string[]) => segments.value.filter((s) => kinds.includes(s.segment.kind))

const readingThis = computed(() => speech.active && speech.article?.id === a.value?.id)
const speakerIcon = 'M4 9v6h4l5 4V5L8 9H4Zm12.5-.5a5 5 0 0 1 0 7m2.5-10a9 9 0 0 1 0 13'
</script>

<template>
  <article class="mx-auto max-w-[40rem]">
    <RouterLink to="/news" class="mb-4 inline-block text-sm text-muted hover:text-accent">← 返回新聞列表</RouterLink>
    <StateMessage :loading="loading" :error="error" skeleton="article" @retry="reload" />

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

      <h1 class="mb-5 font-serif text-2xl leading-snug font-semibold md:text-[2rem]">
        <SpeakText v-for="s in ofKind('title')" :key="s.index" :article-id="a.id" :segment="s.segment" :index="s.index" />
      </h1>
      <img v-if="a.image_url" :src="a.image_url" alt="" class="mb-6 w-full rounded-lg object-cover" />
      <p v-if="a.summary.trim()" class="mb-6 border-l-2 border-accent pl-4 text-muted">{{ a.summary }}</p>

      <section class="mb-8 space-y-5 text-[17px] leading-[1.85]">
        <p v-for="s in ofKind('content')" :key="s.index" class="whitespace-pre-line">
          <SpeakText :article-id="a.id" :segment="s.segment" :index="s.index" />
        </p>
      </section>

      <section class="mb-8 rounded-lg bg-accent-soft p-5 md:p-6">
        <h2 v-for="s in ofKind('analysis-heading')" :key="s.index" class="mb-3 font-serif font-semibold text-accent">
          <SpeakText :article-id="a.id" :segment="s.segment" :index="s.index" />
        </h2>
        <div class="space-y-3 leading-[1.8]">
          <p v-for="s in ofKind('analysis')" :key="s.index" class="whitespace-pre-line">
            <SpeakText :article-id="a.id" :segment="s.segment" :index="s.index" />
          </p>
        </div>
      </section>

      <section class="border-t border-line pt-5">
        <h2 class="mb-2 text-sm font-semibold text-muted">資料來源</h2>
        <ul class="space-y-1.5 text-sm">
          <li v-for="src in a.sources" :key="src.url">
            <a :href="src.url" target="_blank" rel="noopener noreferrer" class="break-all text-accent hover:underline">
              {{ src.name }}
            </a>
          </li>
        </ul>
      </section>

      <nav aria-label="上一篇與下一篇" class="mt-8 grid grid-cols-2 gap-3 border-t border-line pt-5">
        <RouterLink
          v-if="a.prev_id"
          :to="`/news/${a.prev_id}`"
          class="group rounded-lg border border-line p-3 hover:border-accent"
        >
          <div class="mb-1 text-xs text-muted">← 上一篇</div>
          <div class="line-clamp-2 text-sm leading-snug group-hover:text-accent">{{ a.prev_title }}</div>
        </RouterLink>
        <div v-else />
        <RouterLink
          v-if="a.next_id"
          :to="`/news/${a.next_id}`"
          class="group rounded-lg border border-line p-3 text-right hover:border-accent"
        >
          <div class="mb-1 text-xs text-muted">下一篇 →</div>
          <div class="line-clamp-2 text-sm leading-snug group-hover:text-accent">{{ a.next_title }}</div>
        </RouterLink>
      </nav>
    </template>
  </article>
</template>
