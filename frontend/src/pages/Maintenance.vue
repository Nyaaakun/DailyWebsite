<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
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
  <div class="mx-auto mt-[12vh] max-w-sm text-center">
    <LogoMark :size="56" class="mx-auto" />
    <h1 class="mt-4 font-serif text-2xl font-bold">網站暫停服務中</h1>
    <p class="mt-3 text-sm leading-relaxed text-muted">
      管理者暫時關閉了網站。恢復後這個頁面會自動回到原本的位置，不需要重新整理。
    </p>
    <p v-if="reason" class="mt-4 rounded-md bg-surface px-4 py-3 text-sm">{{ reason }}</p>
  </div>
</template>
