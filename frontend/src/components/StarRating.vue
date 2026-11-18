<script setup lang="ts">
import { computed, ref } from 'vue'

const props = defineProps<{ modelValue: number | null; disabled?: boolean }>()
const emit = defineEmits<{ 'update:modelValue': [value: number | null] }>()

const hover = ref(0)
const shown = computed(() => hover.value || props.modelValue || 0)
const LABELS = ['', '不推', '普通', '還不錯', '好看', '神作']

function pick(n: number) {
  emit('update:modelValue', n === props.modelValue ? null : n)
  hover.value = 0
}

const star = 'M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8-4.3-4.1 5.9-.9z'
</script>

<template>
  <div class="flex items-center gap-2">
    <div class="flex" role="radiogroup" aria-label="評分" @mouseleave="hover = 0">
      <button
        v-for="n in 5"
        :key="n"
        type="button"
        role="radio"
        :aria-checked="modelValue === n"
        :aria-label="`${n} 星`"
        :title="modelValue === n ? '再點一次清除評分' : `${n} 星：${LABELS[n]}`"
        :disabled="disabled"
        class="p-0.5 transition-transform hover:scale-110 disabled:opacity-60"
        :class="n <= shown ? 'text-amber-400' : 'text-line'"
        @mouseenter="hover = n"
        @click="pick(n)"
      >
        <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1" stroke-linejoin="round" aria-hidden="true">
          <path :d="star" />
        </svg>
      </button>
    </div>
    <span class="text-sm text-muted">{{ shown ? `${shown} / 5 · ${LABELS[shown]}` : '尚未評分' }}</span>
  </div>
</template>
