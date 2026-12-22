<script setup lang="ts">
import { useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import Leaf from '../components/Leaf.vue'
import { logout, user } from '../composables/useAuth'
import { close as closePlayer } from '../composables/useSpeech'
import { accountIcons } from '../features'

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

const LINKS = [
  { to: '/account/subscriptions', label: '訂閱一覽', icon: accountIcons.subscriptions },
  { to: '/account/guide', label: '使用說明', icon: accountIcons.guide },
  { to: '/account/feedback', label: '回報問題', icon: accountIcons.feedback, feedback: true },
]
const chevron = 'M9 6l6 6-6 6'
</script>

<script lang="ts">
let lastPage = ''
</script>

<template>
  <div v-if="user" class="mx-auto max-w-[28rem] pb-4">
    <Leaf>
      <section class="flex flex-col items-center px-6 pt-8 pb-6 text-center">
        <img
          v-if="user.picture"
          :src="user.picture"
          alt=""
          referrerpolicy="no-referrer"
          class="size-20 rounded-full ring-4 ring-accent-soft"
        />
        <span
          v-else
          class="grid size-20 place-items-center rounded-full bg-accent-soft font-serif text-3xl font-semibold text-accent"
        >{{ user.name.slice(0, 1) }}</span>
        <h1 class="mt-4 max-w-full truncate font-serif text-2xl font-semibold">{{ user.name }}</h1>
        <p class="mt-0.5 max-w-full truncate text-sm text-muted">{{ user.email }}</p>
        <span v-if="user.is_admin" class="mt-2 rounded-full bg-accent-soft px-2.5 py-0.5 text-xs text-accent">管理者</span>
      </section>

      <nav class="border-t border-line">
        <RouterLink
          v-for="l in LINKS"
          :key="l.to"
          :to="l.feedback && lastPage ? { path: l.to, query: { from: lastPage } } : l.to"
          class="group flex items-center gap-3 border-b border-line px-6 py-3.5 transition hover:bg-accent-soft/60 focus-visible:bg-accent-soft/60 focus-visible:outline-none"
        >
          <Icon :d="l.icon" :size="20" class="text-accent" />
          <span class="flex-1 font-medium">{{ l.label }}</span>
          <Icon :d="chevron" :size="16" class="text-muted transition group-hover:translate-x-0.5 group-hover:text-accent" />
        </RouterLink>
      </nav>

      <div class="flex items-center justify-between px-6 py-4">
        <button
          type="button"
          class="rounded-full border border-line px-4 py-1 text-sm text-muted transition hover:border-accent hover:text-accent"
          @click="signOut"
        >登出</button>
        <RouterLink to="/account/delete" class="inline-flex items-center gap-1 text-sm text-muted transition hover:text-today">
          <Icon :d="accountIcons.delete" :size="15" />刪除帳號
        </RouterLink>
      </div>
    </Leaf>
  </div>
</template>
