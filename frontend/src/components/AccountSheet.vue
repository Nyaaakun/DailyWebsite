<script setup lang="ts">
import Icon from './Icon.vue'
import Leaf from './Leaf.vue'

// Layout for the pages under the account page (and the privacy page): a back link, then a calendar sheet headed by icon + title.
withDefaults(
  defineProps<{ title: string; icon: string; danger?: boolean; backTo?: string; backLabel?: string }>(),
  { backTo: '/account', backLabel: '返回帳號' },
)
</script>

<template>
  <div class="mx-auto max-w-[36rem] pb-6">
    <RouterLink :to="backTo" class="mb-4 inline-block text-sm text-muted hover:text-accent">← {{ backLabel }}</RouterLink>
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
