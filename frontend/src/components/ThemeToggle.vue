<script setup lang="ts">
import { useTheme } from '../composables/useTheme'
import Icon from './Icon.vue'

const { theme, toggle } = useTheme()
const sun = 'M12 4V2m0 20v-2m8-8h2M2 12h2m13.66-5.66 1.41-1.41M4.93 19.07l1.41-1.41m0-11.32L4.93 4.93m14.14 14.14-1.41-1.41M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8Z'
const moon = 'M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5Z'
</script>

<template>
  <button
    type="button"
    class="grid size-9 place-items-center rounded-full text-muted transition hover:bg-surface-2 hover:text-fg"
    :aria-label="theme === 'dark' ? '切換為亮色' : '切換為暗色'"
    :title="theme === 'dark' ? '切換為亮色' : '切換為暗色'"
    @click="toggle"
  >
    <Icon :d="theme === 'dark' ? sun : moon" />
  </button>
</template>
