<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { speech } from '../composables/useSpeech'
import Icon from './Icon.vue'

// Shows up once the page has been scrolled about a screen down; sits above the phone tab bar and the player.
const shown = ref(false)
const onScroll = () => (shown.value = window.scrollY > window.innerHeight * 0.8)
onMounted(() => {
  window.addEventListener('scroll', onScroll, { passive: true })
  onScroll()
})
onBeforeUnmount(() => window.removeEventListener('scroll', onScroll))

function toTop() {
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  window.scrollTo({ top: 0, behavior: still ? 'auto' : 'smooth' })
}
const arrow = 'M12 19V5M5 12l7-7 7 7'
</script>

<template>
  <Transition
    enter-from-class="translate-y-3 opacity-0"
    leave-to-class="translate-y-3 opacity-0"
    enter-active-class="transition duration-200"
    leave-active-class="transition duration-200"
  >
    <button
      v-if="shown"
      type="button"
      aria-label="回到最上面"
      title="回到最上面"
      class="fixed right-4 z-30 grid size-11 place-items-center rounded-full bg-surface text-fg shadow-lg ring-1 ring-line transition hover:text-accent hover:ring-accent focus-visible:ring-2 focus-visible:ring-accent focus-visible:outline-none md:right-6"
      :class="
        speech.active
          ? 'bottom-[calc(13rem+env(safe-area-inset-bottom))] md:bottom-36'
          : 'bottom-[calc(5rem+env(safe-area-inset-bottom))] md:bottom-8'
      "
      @click="toTop"
    >
      <Icon :d="arrow" :size="20" />
    </button>
  </Transition>
</template>
