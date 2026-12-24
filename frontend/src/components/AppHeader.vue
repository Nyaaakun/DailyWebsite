<script setup lang="ts">
import { computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { adminPending, adminPendingTotal, refreshAdminBadge } from '../composables/useAdminBadge'
import { logout, user } from '../composables/useAuth'
import { close as closePlayer } from '../composables/useSpeech'
import { features } from '../features'
import Icon from './Icon.vue'
import LogoMark from './LogoMark.vue'
import ThemeToggle from './ThemeToggle.vue'

defineProps<{ width: string }>()

const router = useRouter()
const route = useRoute()
watch([() => route.path, user], () => refreshAdminBadge(), { immediate: true })
const badgeText = computed(() =>
  [adminPending.access && `${adminPending.access} 件使用申請`, adminPending.takedown && `${adminPending.takedown} 件移除申請`]
    .filter(Boolean)
    .join('、') + '待處理',
)
const adminIcon = 'M12 3 4 6v6c0 4.5 3.4 8.2 8 9 4.6-.8 8-4.5 8-9V6l-8-3ZM9 12l2 2 4-4'
const logoutIcon = 'M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3M10 16l-4-4 4-4M6 12h10'

async function signOut() {
  closePlayer()
  await logout()
  router.replace('/login')
}
</script>

<template>
  <header class="sticky top-0 z-30 border-b border-line bg-bg/85 backdrop-blur">
    <div class="mx-auto flex h-14 items-center gap-2 px-4 md:px-6 lg:px-12 xl:px-20" :class="width">
      <RouterLink to="/" class="mr-4 flex items-center gap-2 font-bold tracking-tight">
        <LogoMark />
        <span>Daily</span>
      </RouterLink>

      <nav class="hidden items-center gap-1 md:flex">
        <RouterLink
          v-for="f in features"
          :key="f.key"
          :to="f.path"
          class="flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-sm text-muted transition hover:bg-surface-2 hover:text-fg"
          active-class="!bg-accent-soft !text-accent font-medium"
        >
          <Icon :d="f.icon" :size="18" />
          {{ f.label }}
        </RouterLink>
      </nav>

      <div class="ml-auto flex items-center gap-1">
        <ThemeToggle />
        <template v-if="user">
          <RouterLink
            v-if="user.is_admin"
            to="/admin"
            class="relative grid size-9 place-items-center rounded-full text-muted transition hover:bg-surface-2 hover:text-fg"
            active-class="!bg-accent-soft !text-accent"
            :aria-label="adminPendingTotal ? `管理（${badgeText}）` : '管理'"
            :title="adminPendingTotal ? `管理：${badgeText}` : '管理'"
          >
            <Icon :d="adminIcon" />
            <span
              v-if="adminPendingTotal"
              aria-hidden="true"
              class="absolute -top-0.5 -right-0.5 grid h-[18px] min-w-[18px] place-items-center rounded-full bg-today px-1 text-[11px] leading-none font-semibold text-white tabular-nums ring-2 ring-bg"
            >{{ adminPendingTotal > 99 ? '99+' : adminPendingTotal }}</span>
          </RouterLink>
          <RouterLink
            to="/account"
            class="ml-1 rounded-full ring-accent ring-offset-2 ring-offset-bg transition hover:ring-2"
            active-class="ring-2"
            :aria-label="`帳號與使用說明（${user.name}）`"
            :title="`${user.name}（${user.email}）｜帳號與使用說明`"
          >
            <img v-if="user.picture" :src="user.picture" alt="" referrerpolicy="no-referrer" class="size-8 rounded-full" />
            <span
              v-else
              class="grid size-8 place-items-center rounded-full bg-accent-soft text-sm font-semibold text-accent"
            >{{ user.name.slice(0, 1) }}</span>
          </RouterLink>
          <button
            type="button"
            class="grid size-9 place-items-center rounded-full text-muted transition hover:bg-surface-2 hover:text-fg"
            aria-label="登出"
            title="登出"
            @click="signOut"
          >
            <Icon :d="logoutIcon" />
          </button>
        </template>
      </div>
    </div>
  </header>
</template>
