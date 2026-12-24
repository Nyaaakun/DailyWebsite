import { forgetUser } from '../composables/useAuth'
import { router } from '../router'
import type { AccessRequest, AcgItem, AcgList, AlertLevel, AllowedEmail, Maintenance, TakedownForm, TakedownRequest, BlockedContent, AnimeDetail, Subscriptions, SubscriptionKind, AnimeSearchItem, Article, ArticleSummary, NewsPage, Schedule, Slide, Tracked } from './types'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  if (res.status === 401) {
    forgetUser()
    const next = router.currentRoute.value.fullPath
    router.replace({ path: '/login', query: { next } })
    throw new Error('請先登入')
  }
  if (res.status === 503) {
    const body = await res.clone().json().catch(() => null)
    if (body?.detail === 'maintenance' && router.currentRoute.value.path !== '/maintenance') {
      router.replace({ path: '/maintenance', query: { next: router.currentRoute.value.fullPath } })
      throw new Error('網站暫停服務中')
    }
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null)
    throw new Error(typeof body?.detail === 'string' ? body.detail : `${res.status} ${res.statusText}`)
  }
  if (res.status === 204) return undefined as T
  return res.json()
}

export const api = {
  digest: () => request<{ slides: Slide[] }>('/api/digest/today'),
  newsPage: (page = 1) => request<NewsPage>(`/api/news?page=${page}`),
  searchNews: (q: string) => request<ArticleSummary[]>(`/api/news/search?q=${encodeURIComponent(q)}`),
  article: (id: number | string) => request<Article>(`/api/news/${id}`),
  schedule: () => request<Schedule>('/api/anime/schedule'),
  anime: (id: number | string) => request<AnimeDetail>(`/api/anime/${id}`),
  rate: (id: number, rating: number | null) =>
    request<AnimeDetail>(`/api/anime/${id}/rating`, { method: 'PUT', body: JSON.stringify({ rating }) }),
  searchAnime: (q: string) => request<AnimeSearchItem[]>(`/api/anime/search?q=${encodeURIComponent(q)}`),
  trackedAnime: () => request<Tracked>('/api/anime/tracked'),
  allAnime: () => request<Tracked>('/api/anime/all'),
  track: (id: number, isTracked: boolean) =>
    request<AnimeDetail>(`/api/anime/${id}/track`, {
      method: 'PATCH',
      body: JSON.stringify({ is_tracked: isTracked }),
    }),
  acg: (past = false) => request<AcgList>(`/api/acg${past ? '?past=true' : ''}`),
  trackAcg: (id: number, isTracked: boolean) =>
    request<AcgItem>(`/api/acg/${id}/track`, { method: 'PUT', body: JSON.stringify({ is_tracked: isTracked }) }),
  subscriptions: () => request<Subscriptions>('/api/subscriptions'),
  setSubscription: (kind: SubscriptionKind, subscribed: boolean) =>
    request<Subscriptions>(`/api/subscriptions/${kind}`, { method: 'PUT', body: JSON.stringify({ subscribed }) }),
  maintenance: () => request<Maintenance>('/api/maintenance'),
  setMaintenance: (on: boolean, reason = '') =>
    request<Maintenance>('/api/admin/maintenance', { method: 'PUT', body: JSON.stringify({ on, reason }) }),
  testAlert: (level: AlertLevel) =>
    request<{ sent: boolean }>('/api/admin/alerts/test', { method: 'POST', body: JSON.stringify({ level }) }),
  allowedEmails: () => request<AllowedEmail[]>('/api/admin/allowed-emails'),
  addAllowedEmail: (email: string) =>
    request<AllowedEmail[]>('/api/admin/allowed-emails', { method: 'POST', body: JSON.stringify({ email }) }),
  removeAllowedEmail: (email: string) =>
    request<AllowedEmail[]>(`/api/admin/allowed-emails/${encodeURIComponent(email)}`, { method: 'DELETE' }),
  accessRequests: () => request<AccessRequest[]>('/api/admin/access-requests'),
  approveRequest: (email: string) =>
    request<{ mailed: boolean; requests: AccessRequest[]; allowed: AllowedEmail[] }>(
      `/api/admin/access-requests/${encodeURIComponent(email)}/approve`,
      { method: 'POST' },
    ),
  rejectRequest: (email: string) =>
    request<AccessRequest[]>(`/api/admin/access-requests/${encodeURIComponent(email)}/reject`, { method: 'POST' }),
  takedownRequests: () => request<TakedownRequest[]>('/api/admin/takedown'),
  takedownDone: (id: number, resolution: string) =>
    request<TakedownRequest[]>(`/api/admin/takedown/${id}/done`, { method: 'POST', body: JSON.stringify({ resolution }) }),
  // Admin removals (also added to the block list).
  blocked: () => request<BlockedContent[]>('/api/admin/blocked'),
  unblock: (id: number) => request<BlockedContent[]>(`/api/admin/blocked/${id}`, { method: 'DELETE' }),
  removeNews: (id: number) => request<void>(`/api/admin/news/${id}`, { method: 'DELETE' }),
  removeAnimeImage: (id: number) => request<void>(`/api/admin/anime/${id}/clear-image`, { method: 'POST' }),
  removeAnimeSynopsis: (id: number) => request<void>(`/api/admin/anime/${id}/clear-synopsis`, { method: 'POST' }),
  removeAcg: (id: number) => request<void>(`/api/admin/acg/${id}`, { method: 'DELETE' }),
  removeAcgImage: (id: number) => request<void>(`/api/admin/acg/${id}/clear-image`, { method: 'POST' }),
  // Public form: no login, so no redirect on errors; field problems get one plain message.
  async sendTakedown(form: TakedownForm) {
    const res = await fetch('/api/takedown', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(form),
    })
    if (res.ok) return
    if (res.status === 422) throw new Error('請確認必填欄位都有填，email 格式也正確。')
    const body = await res.json().catch(() => null)
    throw new Error(typeof body?.detail === 'string' ? body.detail : '送出失敗，請稍後再試。')
  },
}
