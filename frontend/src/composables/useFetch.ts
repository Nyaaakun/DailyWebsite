import { ref, watch, type WatchSource } from 'vue'

export function useFetch<T>(loader: () => Promise<T>, source?: WatchSource) {
  const data = ref<T | null>(null)
  const loading = ref(true)
  const error = ref<string | null>(null)

  async function load() {
    loading.value = true
    error.value = null
    try {
      data.value = await loader()
    } catch (e) {
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      loading.value = false
    }
  }

  if (source) watch(source, load)
  load()
  return { data, loading, error, reload: load }
}
