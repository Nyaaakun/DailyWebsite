<script setup lang="ts">
import { features, homeIcon } from '../features'
import Icon from './Icon.vue'

const tabs = [{ key: 'home', label: '首頁', path: '/', icon: homeIcon }, ...features]
</script>

<template>
  <nav
    class="fixed inset-x-0 bottom-0 z-30 border-t border-line bg-surface/95 backdrop-blur md:hidden"
    style="padding-bottom: env(safe-area-inset-bottom)"
  >
    <div class="flex">
      <RouterLink
        v-for="t in tabs"
        :key="t.key"
        :to="t.path"
        class="flex flex-1 flex-col items-center gap-0.5 py-2 text-[11px] text-muted"
        :exact-active-class="t.path === '/' ? '!text-accent' : ''"
        :active-class="t.path === '/' ? '' : '!text-accent'"
      >
        <Icon :d="t.icon" :size="22" />
        {{ t.label }}
      </RouterLink>
    </div>
  </nav>
</template>
