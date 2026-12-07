<script setup lang="ts">
defineProps<{ size?: number }>()
</script>

<template>
  <svg :width="size ?? 30" :height="size ?? 30" viewBox="0 0 64 64" aria-hidden="true">
    <rect width="64" height="64" rx="14" fill="#2b4c9b" />
    <path d="M15 22h36v32H15z" fill="#93abea" />
    <path d="M12 19h40v25L42 54H12z" fill="#fbfcfa" />
    <path d="M52 44 42 54V47a3 3 0 0 1 3-3z" fill="#c9d2e6" />
    <rect x="10" y="11" width="44" height="9" rx="3" fill="#1b2f63" />
    <circle cx="21" cy="15.5" r="1.8" fill="#93abea" />
    <circle cx="43" cy="15.5" r="1.8" fill="#93abea" />
    <circle cx="41" cy="31" r="5.5" fill="#c4302b" />
    <rect x="18" y="27" width="15" height="3.5" rx="1.75" fill="#2b4c9b" />
    <rect x="18" y="35" width="28" height="3" rx="1.5" fill="#93abea" />
    <rect x="18" y="42" width="20" height="3" rx="1.5" fill="#93abea" />
  </svg>
</template>
