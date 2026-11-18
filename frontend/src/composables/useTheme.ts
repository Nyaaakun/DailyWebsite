import { ref } from 'vue'

type Theme = 'light' | 'dark'

const media = window.matchMedia('(prefers-color-scheme: dark)')

function readSaved(): Theme | null {
  try {
    const t = localStorage.getItem('theme')
    return t === 'light' || t === 'dark' ? t : null
  } catch {
    return null
  }
}

const current = ref<Theme>(readSaved() ?? (media.matches ? 'dark' : 'light'))

media.addEventListener('change', (e) => {
  if (!readSaved()) current.value = e.matches ? 'dark' : 'light'
})

export function useTheme() {
  function toggle() {
    current.value = current.value === 'dark' ? 'light' : 'dark'
    document.documentElement.dataset.theme = current.value
    try {
      localStorage.setItem('theme', current.value)
    } catch {}
  }
  return { theme: current, toggle }
}
