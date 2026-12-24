<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import AppHeader from './components/AppHeader.vue'
import MobileTabBar from './components/MobileTabBar.vue'
import PlayerBar from './components/PlayerBar.vue'
import { speech } from './composables/useSpeech'
import { navigating } from './router'

const route = useRoute()
const width = computed(() => (route.meta.wide ? 'max-w-[1600px]' : 'max-w-6xl'))
const bare = computed(() => !!route.meta.public)
</script>

<template>
  <div class="min-h-dvh font-sans">
    <!-- page-change progress bar: only shows if the change takes a moment -->
    <div v-if="navigating" aria-hidden="true" class="pointer-events-none fixed inset-x-0 top-0 z-[60] h-0.5 overflow-hidden">
      <div class="nav-progress h-full w-2/5 bg-accent" />
    </div>
    <AppHeader v-if="!bare" :width="width" />
    <main
      class="mx-auto px-4 pt-4 md:px-6 md:pt-8 lg:px-12 xl:px-20"
      :class="[width, speech.active ? 'pb-56 md:pb-36' : 'pb-24 md:pb-12']"
    >
      <RouterView />
      <footer v-if="route.path !== '/privacy'" class="mt-16 text-center text-xs text-muted">
        <RouterLink to="/privacy" class="underline-offset-4 hover:text-accent hover:underline">隱私權政策</RouterLink>
      </footer>
    </main>
    <PlayerBar v-if="!bare" />
    <MobileTabBar v-if="!bare" />
  </div>
</template>
