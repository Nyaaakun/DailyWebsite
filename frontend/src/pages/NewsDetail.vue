<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import AdminButton from '../components/AdminButton.vue'
import BackToTop from '../components/BackToTop.vue'
import Icon from '../components/Icon.vue'
import Leaf from '../components/Leaf.vue'
import SpeakText from '../components/SpeakText.vue'
import StateMessage from '../components/StateMessage.vue'
import { useFetch } from '../composables/useFetch'
import { speech, start } from '../composables/useSpeech'
import { formatLong } from '../utils/date'
import { buildSegments } from '../utils/segments'

const route = useRoute()
const router = useRouter()
const gone = computed(() => error.value === '找不到這篇新聞')
const id = computed(() => String(route.params.id))
const { data: a, loading, error, reload } = useFetch(() => api.article(id.value), id)

const segments = computed(() =>
  a.value ? buildSegments(a.value).map((segment, index) => ({ segment, index })) : [],
)
const ofKind = (...kinds: string[]) => segments.value.filter((s) => kinds.includes(s.segment.kind))

const readingThis = computed(() => speech.active && speech.article?.id === a.value?.id)

// Shown under each source name so the destination is visible before clicking.
function host(url: string) {
  try {
    return new URL(url).hostname.replace(/^www\./, '')
  } catch {
    return url
  }
}

const CATEGORY = {
  international: { label: '國際新聞', icon: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM3 12h18M12 3c2.5 2.7 3.5 5.7 3.5 9s-1 6.3-3.5 9c-2.5-2.7-3.5-5.7-3.5-9s1-6.3 3.5-9Z' },
  tech: { label: '科技新聞', icon: 'M7 7h10v10H7zM10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4' },
} as const
const prevIcon = 'M15 6l-6 6 6 6'
const nextIcon = 'M9 6l6 6-6 6'
const outIcon = 'M14 4h6v6M20 4l-9 9M18 14v5H5V6h5'
const bulbIcon = 'M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.4 1 1.1 1 1.9V16h5v-.2c0-.8.4-1.5 1-1.9A6 6 0 0 0 12 3Z'
const speakerIcon = 'M4 9v6h4l5 4V5L8 9H4Zm12.5-.5a5 5 0 0 1 0 7m2.5-10a9 9 0 0 1 0 13'
</script>

<template>
  <article class="mx-auto max-w-[44rem] [overflow-wrap:anywhere]">
    <RouterLink to="/news" class="mb-4 inline-flex items-center gap-1 text-sm text-muted transition-colors hover:text-accent">
      <Icon :d="prevIcon" :size="15" />新聞列表
    </RouterLink>
    <!-- removed (e.g. after a copyright request) or older than the one-year keep: say so plainly, no retry -->
    <div v-if="gone" class="flex flex-col items-center rounded-lg bg-surface px-6 py-14 text-center shadow-[0_1px_0_var(--border)] ring-1 ring-line">
      <p class="font-serif text-lg font-semibold">這篇新聞已經不在了</p>
      <p class="mt-1.5 max-w-sm text-sm text-muted">可能已經被移除，或超過一年的保存期限。</p>
      <RouterLink to="/news" class="mt-4 rounded-full bg-accent px-5 py-1.5 text-sm font-medium text-on-accent">看其他新聞</RouterLink>
    </div>
    <StateMessage v-else :loading="loading" :error="error" skeleton="article" @retry="reload" />

    <template v-if="a">
      <Leaf>
        <div class="px-5 pt-6 pb-8 sm:px-10 sm:pt-8 md:px-14 md:pb-12">
          <!-- section, date and position in the day; read-aloud on the right -->
          <div class="flex flex-wrap items-center gap-x-3 gap-y-2 text-sm">
            <span class="flex items-center gap-1.5 font-semibold text-accent">
              <Icon :d="CATEGORY[a.category].icon" :size="16" />{{ CATEGORY[a.category].label }}
            </span>
            <span class="text-muted">{{ formatLong(a.date) }}</span>
            <span class="text-muted">第 {{ a.order }} 則</span>
            <button
              v-if="speech.supported"
              type="button"
              class="ml-auto flex items-center gap-1.5 rounded-full bg-accent px-4 py-1.5 font-medium text-on-accent shadow-sm transition hover:opacity-90"
              @click="start(a)"
            >
              <Icon :d="speakerIcon" :size="16" />
              {{ readingThis ? '從頭朗讀' : '朗讀' }}
            </button>
          </div>

          <h1 class="mt-4 font-serif text-[1.75rem] leading-[1.35] font-bold md:text-[2.25rem]">
            <SpeakText v-for="s in ofKind('title')" :key="s.index" :article-id="a.id" :segment="s.segment" :index="s.index" />
          </h1>

          <p v-if="a.summary.trim()" class="mt-4 font-serif text-lg leading-relaxed text-muted">{{ a.summary }}</p>

          <div aria-hidden="true" class="mt-6 h-1 w-14 rounded-full bg-today" />

          <img
            v-if="a.image_url"
            :src="a.image_url"
            alt=""
            referrerpolicy="no-referrer"
            class="mt-7 max-h-[26rem] w-full rounded-md bg-surface-2 object-cover"
            @error="($event.target as HTMLImageElement).remove()"
          />

          <section class="mt-7 space-y-6 text-[17.5px] leading-[1.95]">
            <p v-for="s in ofKind('content')" :key="s.index" class="whitespace-pre-line">
              <SpeakText :article-id="a.id" :segment="s.segment" :index="s.index" />
            </p>
          </section>

          <!-- the analysis reads like a note pinned to the page -->
          <section class="mt-10 rounded-lg border-l-4 border-accent bg-accent-soft px-5 pt-5 pb-6 md:px-7">
            <h2 v-for="s in ofKind('analysis-heading')" :key="s.index" class="mb-3 flex items-center gap-2 font-serif text-lg font-bold text-accent">
              <Icon :d="bulbIcon" :size="20" class="shrink-0" />
              <span><SpeakText :article-id="a.id" :segment="s.segment" :index="s.index" /></span>
            </h2>
            <div class="space-y-3 text-[16.5px] leading-[1.9]">
              <p v-for="s in ofKind('analysis')" :key="s.index" class="whitespace-pre-line">
                <SpeakText :article-id="a.id" :segment="s.segment" :index="s.index" />
              </p>
            </div>
          </section>

          <section v-if="a.sources.length" class="mt-10">
            <h2 class="mb-3 flex items-center gap-3 text-sm font-semibold text-muted">
              資料來源<span aria-hidden="true" class="h-px flex-1 bg-line" />
            </h2>
            <ul class="grid grid-cols-1 gap-2 sm:grid-cols-2">
              <li v-for="src in a.sources" :key="src.url">
                <a
                  :href="src.url"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="group flex h-full items-center gap-3 rounded-md border border-line px-3.5 py-2.5 transition hover:border-accent"
                >
                  <span class="min-w-0 flex-1">
                    <span class="line-clamp-2 text-sm font-medium group-hover:text-accent" :title="src.name">{{ src.name }}</span>
                    <span class="block truncate text-xs text-muted">{{ host(src.url) }}</span>
                  </span>
                  <Icon :d="outIcon" :size="15" class="shrink-0 text-muted group-hover:text-accent" />
                </a>
              </li>
            </ul>
          </section>
        </div>
      </Leaf>

      <div class="mt-4 flex justify-end">
        <AdminButton
          label="移除這篇新聞"
          :confirm="`移除「${a.title}」？文章會永久刪除，引用的來源之後也不會再被匯入。`"
          :action="() => api.removeNews(a!.id)"
          @done="router.replace('/news')"
        />
      </div>

      <nav aria-label="上一篇與下一篇" class="mt-8 grid grid-cols-2 gap-3">
        <RouterLink
          v-if="a.prev_id"
          :to="`/news/${a.prev_id}`"
          class="group flex items-center gap-2 rounded-lg bg-surface p-4 shadow-[0_1px_0_var(--border)] ring-1 ring-line transition hover:ring-accent"
        >
          <Icon :d="prevIcon" :size="18" class="shrink-0 text-muted transition-transform group-hover:-translate-x-0.5 group-hover:text-accent" />
          <span class="min-w-0">
            <span class="block text-xs text-muted">上一篇</span>
            <span class="mt-0.5 line-clamp-2 font-serif text-[15px] leading-snug font-semibold group-hover:text-accent">{{ a.prev_title }}</span>
          </span>
        </RouterLink>
        <div v-else />
        <RouterLink
          v-if="a.next_id"
          :to="`/news/${a.next_id}`"
          class="group flex items-center justify-end gap-2 rounded-lg bg-surface p-4 text-right shadow-[0_1px_0_var(--border)] ring-1 ring-line transition hover:ring-accent"
        >
          <span class="min-w-0">
            <span class="block text-xs text-muted">下一篇</span>
            <span class="mt-0.5 line-clamp-2 font-serif text-[15px] leading-snug font-semibold group-hover:text-accent">{{ a.next_title }}</span>
          </span>
          <Icon :d="nextIcon" :size="18" class="shrink-0 text-muted transition-transform group-hover:translate-x-0.5 group-hover:text-accent" />
        </RouterLink>
      </nav>
    </template>
    <BackToTop />
  </article>
</template>
