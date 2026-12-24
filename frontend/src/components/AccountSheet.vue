<script setup lang="ts">
import { useRouter } from 'vue-router'
import { user } from '../composables/useAuth'
import Icon from './Icon.vue'
import Leaf from './Leaf.vue'

// Layout for the pages under the account page (and the privacy page): a back link, then a calendar sheet headed by icon + title.
// `previous`: the back link returns to wherever the reader came from (home or login when opened directly).
withDefaults(
  defineProps<{ title: string; icon: string; danger?: boolean; backTo?: string; backLabel?: string; previous?: boolean }>(),
  { backTo: '/account', backLabel: '返回帳號' },
)
const router = useRouter()
function goBack() {
  if (window.history.state?.back) router.back()
  else router.push(user.value ? '/' : '/login')
}
</script>

<template>
  <div class="mx-auto max-w-[36rem] pb-6">
    <button v-if="previous" type="button" class="mb-4 inline-block text-sm text-muted hover:text-accent" @click="goBack">← 返回上一頁</button>
    <RouterLink v-else :to="backTo" class="mb-4 inline-block text-sm text-muted hover:text-accent">← {{ backLabel }}</RouterLink>
    <Leaf :danger="danger">
      <header class="flex items-center gap-3 border-b border-line px-6 pt-7 pb-5 sm:px-8">
        <span
          class="grid size-11 shrink-0 place-items-center rounded-full"
          :class="danger ? 'bg-today-soft text-today' : 'bg-accent-soft text-accent'"
        >
          <Icon :d="icon" :size="22" />
        </span>
        <div class="min-w-0">
          <h1 class="font-serif text-2xl font-semibold">{{ title }}</h1>
          <slot name="subtitle" />
        </div>
      </header>
      <div class="px-6 py-6 leading-relaxed sm:px-8">
        <slot />
      </div>
    </Leaf>
  </div>
</template>
