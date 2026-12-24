import { computed, reactive } from 'vue'
import { user } from './useAuth'

// Things waiting for the admin (removal requests, access requests), shown as a badge on the admin button.
export const adminPending = reactive({ takedown: 0, access: 0 })
export const adminPendingTotal = computed(() => adminPending.takedown + adminPending.access)
let last = 0

export async function refreshAdminBadge(force = false) {
  if (!user.value?.is_admin) {
    adminPending.takedown = adminPending.access = 0
    return
  }
  // Checked on page changes, but at most once a minute unless something just changed.
  if (!force && Date.now() - last < 60_000) return
  last = Date.now()
  try {
    const res = await fetch('/api/admin/pending-count')
    if (!res.ok) return
    const body = await res.json()
    adminPending.takedown = body.takedown ?? 0
    adminPending.access = body.access ?? 0
  } catch {
    // Badge only; ignore network errors.
  }
}
