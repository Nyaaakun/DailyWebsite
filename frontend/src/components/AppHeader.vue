<script setup lang="ts">
import { features } from '../features'
import Icon from './Icon.vue'
import ThemeToggle from './ThemeToggle.vue'

defineProps<{ width: string }>()
const today = new Date().getDate()
</script>

<template>
  <header class="sticky top-0 z-30 border-b border-line bg-bg/85 backdrop-blur">
    <div class="mx-auto flex h-14 items-center gap-2 px-4 md:px-6" :class="width">
      <RouterLink to="/" class="mr-4 flex items-center gap-2 font-bold tracking-tight">
        <span class="grid h-8 w-7 place-items-center rounded-[5px] border border-line bg-surface pt-1.5 font-serif text-[15px] leading-none font-black tabular-nums shadow-[inset_0_6px_0_var(--today)]" aria-hidden="true">{{ today }}</span>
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

      <div class="ml-auto">
        <ThemeToggle />
      </div>
    </div>
  </header>
</template>
