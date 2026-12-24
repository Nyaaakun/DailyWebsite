<script setup lang="ts">
import { computed, reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import type { Slide } from '../api/types'
import AnimeDetail from '../components/AnimeDetail.vue'
import Icon from '../components/Icon.vue'
import ImageCredit from '../components/ImageCredit.vue'
import StateMessage from '../components/StateMessage.vue'
import { useFetch } from '../composables/useFetch'
import { featureByKey } from '../features'
import { formatEpisode, formatLong } from '../utils/date'

const { data, loading, error } = useFetch(api.digest)

// Anime posters link to ?id=, which opens the show's detail card over this page.
const route = useRoute()
const router = useRouter()
const openId = computed(() => (route.query.id ? Number(route.query.id) : null))
function closeDetail() {
  if (window.history.state?.back) router.back()
  else router.replace({ query: { ...route.query, id: undefined } })
}

const now = new Date()
const WEEKDAY_FULL = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六']
const leaf = {
  day: now.getDate(),
  month: `${now.getMonth() + 1} 月`,
  year: now.getFullYear(),
  weekday: WEEKDAY_FULL[now.getDay()],
}

// "國際新聞 · 3 則" → title and count, so the count can sit quietly beside the title.
const split = (h: string) => {
  const [title, count = ''] = h.split(' · ')
  return { title, count }
}
const action = (f: string) => (f === 'news' ? '看所有新聞' : f === 'acg' ? '看全部 ACG 新品與活動' : '看當季動畫')

// News lines open their article here; ACG lines and the ACG picture go straight to the official site (or the source).
const isExternal = (url: string) => /^https?:///.test(url)
const external = (href: string) => ({ href, target: '_blank', rel: 'noopener noreferrer' })
const linkTag = (url?: string) => (!url ? 'div' : isExternal(url) ? 'a' : 'RouterLink')
const linkAttrs = (url?: string) => (!url ? {} : isExternal(url) ? external(url) : { to: url })

// Calendar banner on top, the news cards side by side under it, anime and ACG full width below.
const span = (slides: { feature: string }[], i: number) =>
  slides[i].feature !== 'news' || slides.filter((s) => s.feature === 'news').length < 2 ? 'md:col-span-2' : ''

// ACG picture: the server sends a few random candidates; a picture that fails to load moves on to the next one.
const tries = reactive(new Map<number, number>())
const picture = (s: Slide, i: number) => {
  const list = s.images?.length ? s.images : s.image_url ? [{ url: s.image_url, link: s.image_link ?? null }] : []
  return list[tries.get(i) ?? 0] ?? null
}
function nextPicture(i: number) {
  tries.set(i, (tries.get(i) ?? 0) + 1)
}
const brokenPoster = reactive(new Set<string>())
const chevron = 'M9 6l6 6-6 6'
</script>

<template>
  <div class="grid grid-cols-1 gap-5 md:grid-cols-2">
    <h1 class="sr-only">今天</h1>
    <!-- today's calendar leaf, laid sideways as a banner -->
    <div class="mb-2 md:col-span-2">
      <div aria-hidden="true" class="flex h-6 items-center justify-around rounded-t-md bg-[var(--binding)] px-[18%]">
        <span v-for="n in 4" :key="n" class="size-2.5 rounded-full bg-bg shadow-[inset_0_1px_2px_rgb(0_0_0/0.5)]" />
      </div>
      <div class="relative">
        <div aria-hidden="true" class="absolute inset-x-2 top-4 -bottom-2.5 rounded-b-sm bg-surface-2" />
        <div aria-hidden="true" class="absolute inset-x-1 top-4 -bottom-1.5 rounded-b-sm bg-surface shadow-[0_1px_0_var(--border)]" />
        <header class="leaf relative flex items-center gap-5 bg-surface px-6 pt-6 pb-5 shadow-[0_1px_0_var(--border)] md:gap-8 md:px-10">
          <p class="font-serif text-7xl leading-none font-black text-today tabular-nums md:text-8xl">{{ leaf.day }}</p>
          <div class="border-l border-line pl-5 md:pl-8">
            <p class="font-serif text-2xl font-semibold tracking-[0.2em] md:text-3xl">{{ leaf.weekday }}</p>
            <p class="mt-1 text-sm text-muted">{{ leaf.year }} 年 {{ leaf.month }}</p>
          </div>
        </header>
      </div>
    </div>

      <StateMessage
        v-if="loading || error || !data?.slides.length"
        class="min-w-0 md:col-span-2"
        :loading="loading"
        :error="error"
        :empty="!data?.slides.length"
        empty-text="今天的新聞和動畫還沒匯入。資料匯入後會顯示在這裡。"
      />

        <article
          v-for="(s, i) in data?.slides"
          :key="i"
          class="flex min-w-0 flex-col overflow-hidden rounded-xl bg-surface shadow-[0_1px_0_var(--border)] ring-1 ring-line sm:flex-row"
          :class="span(data!.slides, i)"
        >
          <!-- only ACG has pictures; the other sections are text cards -->
          <component
            :is="picture(s, i)!.link ? 'a' : 'div'"
            v-if="s.feature === 'acg' && picture(s, i)"
            v-bind="picture(s, i)!.link ? external(picture(s, i)!.link!) : {}"
            tabindex="-1"
            class="group relative aspect-[16/9] shrink-0 overflow-hidden bg-surface-2 sm:aspect-auto sm:w-[38%] lg:w-[42%]"
          >
            <img
              :key="picture(s, i)!.url"
              :src="picture(s, i)!.url"
              alt=""
              referrerpolicy="no-referrer"
              class="absolute inset-0 size-full object-cover transition duration-500 group-hover:scale-105"
              @error="nextPicture(i)"
            />
            <ImageCredit :url="picture(s, i)!.url" />
          </component>

          <div class="flex min-w-0 flex-1 flex-col p-5 md:p-6">
            <p class="flex items-center gap-1.5 text-xs text-muted">
              <span class="flex items-center gap-1 font-medium text-accent">
                <Icon :d="featureByKey(s.feature)?.icon ?? ''" :size="15" />{{ featureByKey(s.feature)?.label }}
              </span>
              <span>{{ formatLong(s.date) }}</span>
            </p>
            <h2 class="mt-1 flex items-baseline gap-2">
              <span class="font-serif text-xl font-bold md:text-2xl">{{ split(s.heading).title }}</span>
              <span class="text-sm text-muted tabular-nums">{{ split(s.heading).count }}</span>
            </h2>

            <!-- anime: poster tiles of the shows that just updated; each opens its detail card -->
            <ul
              v-if="s.feature === 'anime'"
              class="-mx-5 mt-4 mb-5 flex snap-x gap-3 overflow-x-auto px-5 pb-1 no-scrollbar sm:mx-0 sm:grid sm:grid-cols-3 sm:overflow-visible sm:px-0 md:grid-cols-6 md:gap-4"
            >
              <li v-for="(line, j) in s.lines" :key="j" class="w-[40%] shrink-0 snap-start sm:w-auto sm:min-w-0">
                <RouterLink :to="s.line_links?.[j] ?? s.link" class="group/poster block" :title="line">
                  <span class="relative block aspect-[3/4] overflow-hidden rounded-md bg-surface-2 ring-1 ring-line transition group-hover/poster:ring-accent">
                    <template v-if="s.line_images?.[j] && !brokenPoster.has(`${i}-${j}`)">
                      <img
                        :src="s.line_images[j]!"
                        alt=""
                        aria-hidden="true"
                        referrerpolicy="no-referrer"
                        class="absolute inset-0 size-full scale-110 object-cover opacity-60 blur-xl"
                      />
                      <img
                        :src="s.line_images[j]!"
                        :alt="`${line} 宣傳圖`"
                        loading="lazy"
                        decoding="async"
                        referrerpolicy="no-referrer"
                        class="relative size-full object-contain transition duration-300 group-hover/poster:scale-[1.03]"
                        @error="brokenPoster.add(`${i}-${j}`)"
                      />
                    </template>
                    <span v-else class="flex size-full items-center justify-center bg-accent-soft text-accent/50">
                      <Icon :d="featureByKey('anime')?.icon ?? ''" :size="40" />
                    </span>
                  </span>
                  <span class="mt-2 line-clamp-2 text-sm leading-snug font-medium group-hover/poster:text-accent">{{ line }}</span>
                  <span v-if="formatEpisode(s.line_notes?.[j])" class="block truncate text-xs text-muted">{{ formatEpisode(s.line_notes?.[j]) }}</span>
                </RouterLink>
              </li>
            </ul>

            <component
              :is="s.feature === 'news' ? 'ol' : 'ul'"
              v-else
              class="mt-3 mb-4 space-y-0.5 text-[15px] leading-snug"
            >
              <li v-for="(line, j) in s.lines" :key="j">
                <component
                  :is="linkTag(s.line_links?.[j])"
                  v-bind="linkAttrs(s.line_links?.[j])"
                  class="group/line -mx-2 flex gap-2.5 rounded-md px-2 py-1"
                  :class="s.line_links?.[j] && 'transition-colors hover:bg-accent-soft'"
                >
                  <span v-if="s.feature === 'news'" class="w-3.5 shrink-0 font-serif font-bold text-muted tabular-nums">{{ j + 1 }}</span>
                  <span v-else class="mt-[0.45rem] size-1.5 shrink-0 rounded-full bg-accent" />
                  <span
                    class="min-w-0"
                    :class="[s.feature === 'acg' && 'truncate', s.line_links?.[j] && 'group-hover/line:text-accent']"
                    :title="line"
                  >{{ line }}</span>
                </component>
              </li>
            </component>

            <RouterLink
              :to="s.link"
              class="group mt-auto inline-flex items-center gap-1 self-start rounded-full text-sm font-medium text-accent hover:underline hover:underline-offset-4"
            >
              {{ action(s.feature) }}<Icon :d="chevron" :size="15" class="transition-transform group-hover:translate-x-0.5" />
            </RouterLink>
          </div>
        </article>
    <AnimeDetail v-if="openId" :id="openId" @close="closeDetail" />
  </div>
</template>
