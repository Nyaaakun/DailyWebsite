import { ref } from 'vue'
import type { User } from '../api/types'

export const user = ref<User | null>(null)
let checked: Promise<User | null> | null = null

export function loadUser(): Promise<User | null> {
  checked ??= fetch('/api/auth/me')
    .then((res) => (res.ok ? res.json() : null))
    .catch(() => null)
    .then((u: User | null) => (user.value = u))
  return checked
}

export function loginUrl(next = location.pathname + location.search) {
  return `/api/auth/login?next=${encodeURIComponent(next)}`
}

export function forgetUser() {
  user.value = null
  checked = Promise.resolve(null)
}

export async function logout() {
  await fetch('/api/auth/logout', { method: 'POST' }).catch(() => null)
  forgetUser()
}
