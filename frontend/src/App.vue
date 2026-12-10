<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import AppHeader from './components/AppHeader.vue'
import MobileTabBar from './components/MobileTabBar.vue'
import PlayerBar from './components/PlayerBar.vue'
import { speech } from './composables/useSpeech'

const route = useRoute()
const width = computed(() => (route.meta.wide ? 'max-w-[1600px]' : 'max-w-6xl'))
const bare = computed(() => !!route.meta.public)
</script>

<template>
  <div class="min-h-dvh font-sans">
    <AppHeader v-if="!bare" :width="width" />
    <main
      class="mx-auto px-4 pt-4 md:px-6 md:pt-8"
      :class="[width, speech.active ? 'pb-56 md:pb-36' : 'pb-24 md:pb-12']"
    >
      <RouterView />
    </main>
    <PlayerBar v-if="!bare" />
    <MobileTabBar v-if="!bare" />
  </div>
</template>
