<script setup lang="ts">
import { api } from '../api/client'
import Carousel from '../components/Carousel.vue'
import StateMessage from '../components/StateMessage.vue'
import { useFetch } from '../composables/useFetch'

const { data, loading, error } = useFetch(api.digest)
</script>

<template>
  <div>
    <h1 class="mb-4 text-lg font-bold md:mb-6 md:text-2xl">今日更新</h1>
    <StateMessage
      :loading="loading"
      :error="error"
      :empty="!data?.slides.length"
      empty-text="今天還沒有更新內容"
    />
    <Carousel v-if="data?.slides.length" :slides="data.slides" />
  </div>
</template>
