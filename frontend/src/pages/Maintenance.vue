<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Leaf from '../components/Leaf.vue'
import LogoMark from '../components/LogoMark.vue'
import { api } from '../api/client'

const route = useRoute()
const router = useRouter()
const reason = ref('')
let timer: number | undefined

function nextPath() {
  const next = route.query.next
  return typeof next === 'string' && next.startsWith('/') && !next.startsWith('//') ? next : '/'
}

async function check() {
  try {
    const s = await api.maintenance()
    if (!s.on) return router.replace(nextPath())
    reason.value = s.reason
  } catch {
    // keep waiting
  }
}

onMounted(() => {
  check()
  timer = window.setInterval(check, 30_000)
})
onUnmounted(() => window.clearInterval(timer))
</script>

<template>
  <div class="mx-auto mt-[8vh] max-w-sm pb-6">
    <Leaf>
      <section class="px-7 pt-8 pb-8 text-center">
        <div class="flex items-center justify-center gap-2">
          <LogoMark :size="32" />
          <span class="font-serif text-xl font-black">Daily</span>
        </div>
        <p
          aria-hidden="true"
          class="mx-auto my-7 w-fit -rotate-6 rounded-md border-4 border-double border-today px-6 py-1 font-serif text-6xl font-black tracking-[0.2em] text-today opacity-90"
        >休刊</p>
        <h1 class="font-serif text-2xl font-bold">網站暫停服務中</h1>
        <p class="mt-3 text-sm leading-relaxed text-muted">
          管理者暫時關閉了網站。恢復後這個頁面會自動回到原本的位置，不需要重新整理。
        </p>
        <p v-if="reason" class="mt-5 rounded-md bg-surface-2 px-4 py-3 text-left text-sm leading-relaxed">
          <span class="font-semibold">原因：</span>{{ reason }}
        </p>
        <p class="mt-6 inline-flex items-center gap-2 text-xs text-muted">
          <span class="relative flex size-2">
            <span class="absolute inline-flex size-full animate-ping rounded-full bg-accent opacity-60" />
            <span class="relative inline-flex size-2 rounded-full bg-accent" />
          </span>
          每 30 秒自動檢查一次
        </p>
      </section>
    </Leaf>
  </div>
</template>
