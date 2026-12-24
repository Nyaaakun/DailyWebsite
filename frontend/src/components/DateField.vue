<script setup lang="ts">
// A date picker that always reads yyyy/mm/dd, whatever the browser's language.
// The native date input sits invisibly on top of the text, so tapping it still opens the system calendar.
const model = defineModel<string>({ default: '' })
defineProps<{ label: string; min?: string; max?: string }>()

function openPicker(e: Event) {
  try {
    ;(e.target as HTMLInputElement).showPicker?.()
  } catch {
    // Some browsers only allow it on a direct tap; their own picker opens anyway.
  }
}
</script>

<template>
  <span class="relative inline-flex cursor-pointer items-center">
    <span class="tabular-nums" :class="!model && 'text-muted'">{{ model ? model.replaceAll('-', '/') : 'yyyy/mm/dd' }}</span>
    <input
      v-model="model"
      type="date"
      :aria-label="label"
      :min="min || undefined"
      :max="max || undefined"
      class="absolute inset-0 size-full cursor-pointer opacity-0"
      @click="openPicker"
    />
  </span>
</template>
