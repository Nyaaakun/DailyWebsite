<script setup lang="ts">
import { useRouter } from 'vue-router'
import { logout, user } from '../composables/useAuth'
import { close as closePlayer } from '../composables/useSpeech'

const router = useRouter()

async function signOut() {
  closePlayer()
  await logout()
  router.replace('/login')
}

// Hand the page the user came from to the feedback form, so a report says where the problem was.
// Remembered across visits to the account sub-pages, which would otherwise become "back".
const back = router.options.history.state.back
if (typeof back === 'string' && !back.startsWith('/account')) lastPage = back
</script>

<script lang="ts">
let lastPage = ''
</script>

<template>
  <div v-if="user" class="max-w-[40rem] leading-relaxed">
    <section class="flex items-center gap-4">
      <img v-if="user.picture" :src="user.picture" alt="" referrerpolicy="no-referrer" class="size-14 rounded-full" />
      <span
        v-else
        class="grid size-14 place-items-center rounded-full bg-accent-soft text-xl font-semibold text-accent"
      >{{ user.name.slice(0, 1) }}</span>
      <div class="min-w-0 flex-1">
        <h1 class="truncate font-serif text-2xl font-semibold">{{ user.name }}</h1>
        <p class="truncate text-sm text-muted">{{ user.email }}{{ user.is_admin ? '・管理者' : '' }}</p>
      </div>
      <button
        type="button"
        class="shrink-0 rounded-full border border-line px-3.5 py-1 text-sm text-muted transition hover:border-accent hover:text-accent"
        @click="signOut"
      >登出</button>
    </section>

    <nav class="mt-8 divide-y divide-line border-y border-line">
      <RouterLink to="/account/subscriptions" class="flex items-baseline justify-between gap-3 py-3.5 hover:text-accent">
        <span class="font-semibold">訂閱一覽</span>
        <span class="text-sm text-muted">開關 email 通知</span>
      </RouterLink>
      <RouterLink to="/account/guide" class="flex items-baseline justify-between gap-3 py-3.5 hover:text-accent">
        <span class="font-semibold">使用說明</span>
        <span class="text-sm text-muted">各頁面怎麼用</span>
      </RouterLink>
      <RouterLink
        :to="{ path: '/account/feedback', query: lastPage ? { from: lastPage } : {} }"
        class="flex items-baseline justify-between gap-3 py-3.5 hover:text-accent"
      >
        <span class="font-semibold">回報問題</span>
        <span class="text-sm text-muted">問題或建議會寄給管理者</span>
      </RouterLink>
      <RouterLink to="/account/delete" class="flex items-baseline justify-between gap-3 py-3.5 text-today hover:opacity-80">
        <span class="font-semibold">刪除帳號</span>
        <span class="text-sm opacity-80">永久刪除你的資料</span>
      </RouterLink>
    </nav>

    <p class="mt-8 text-sm text-muted">
      網站會存哪些資料，請看<RouterLink to="/privacy" class="underline underline-offset-4 hover:text-accent">隱私權政策</RouterLink>。
    </p>
  </div>
</template>
