<script setup lang="ts">
// A desk-calendar sheet: binding strip on top, paper below, two more sheets peeking out underneath.
// Same look as the home page and login card. `danger` turns the binding red.
defineProps<{ danger?: boolean }>()
</script>

<template>
  <div>
    <div
      aria-hidden="true"
      class="flex h-7 items-center justify-around rounded-t-md px-10"
      :class="danger ? 'bg-today' : 'bg-[var(--binding)]'"
    >
      <span class="size-2.5 rounded-full bg-bg shadow-[inset_0_1px_2px_rgb(0_0_0/0.5)]" />
      <span class="size-2.5 rounded-full bg-bg shadow-[inset_0_1px_2px_rgb(0_0_0/0.5)]" />
    </div>
    <div class="relative">
      <!-- only the bottom strip is tilted: a tilted full-height sheet on a long page sticks out sideways and widens the page on phones -->
      <div aria-hidden="true" class="absolute inset-x-2 -bottom-3 h-24 -rotate-1 rounded-b-sm bg-surface-2" />
      <div aria-hidden="true" class="absolute inset-x-1 top-4 -bottom-1.5 rounded-b-sm bg-surface shadow-[0_1px_0_var(--border)]" />
      <div class="leaf relative rounded-b-sm bg-surface pt-1 shadow-[0_1px_0_var(--border)]">
        <slot />
      </div>
    </div>
  </div>
</template>
