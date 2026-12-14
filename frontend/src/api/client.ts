import { forgetUser } from '../composables/useAuth'
import { router } from '../router'
import type { AllowedEmail, AnimeDetail, Subscriptions, SubscriptionKind, AnimeSearchItem, Article, NewsPage, Schedule, Slide, Tracked } from './types'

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
  if (!res.ok) {
    const body = await res.json().catch(() => null)
    throw new Error(typeof body?.detail === 'string' ? body.detail : `${res.status} ${res.statusText}`)
  }
  return res.json()
}

export const api = {
  digest: () => request<{ slides: Slide[] }>('/api/digest/today'),
  newsPage: (page = 1) => request<NewsPage>(`/api/news?page=${page}`),
  article: (id: number | string) => request<Article>(`/api/news/${id}`),
  schedule: () => request<Schedule>('/api/anime/schedule'),
  anime: (id: number | string) => request<AnimeDetail>(`/api/anime/${id}`),
  rate: (id: number, rating: number | null) =>
    request<AnimeDetail>(`/api/anime/${id}/rating`, { method: 'PUT', body: JSON.stringify({ rating }) }),
  searchAnime: (q: string) => request<AnimeSearchItem[]>(`/api/anime/search?q=${encodeURIComponent(q)}`),
  trackedAnime: () => request<Tracked>('/api/anime/tracked'),
  track: (id: number, isTracked: boolean) =>
    request<AnimeDetail>(`/api/anime/${id}/track`, {
      method: 'PATCH',
      body: JSON.stringify({ is_tracked: isTracked }),
    }),
  subscriptions: () => request<Subscriptions>('/api/subscriptions'),
  setSubscription: (kind: SubscriptionKind, subscribed: boolean) =>
    request<Subscriptions>(`/api/subscriptions/${kind}`, { method: 'PUT', body: JSON.stringify({ subscribed }) }),
  allowedEmails: () => request<AllowedEmail[]>('/api/admin/allowed-emails'),
  addAllowedEmail: (email: string) =>
    request<AllowedEmail[]>('/api/admin/allowed-emails', { method: 'POST', body: JSON.stringify({ email }) }),
  removeAllowedEmail: (email: string) =>
    request<AllowedEmail[]>(`/api/admin/allowed-emails/${encodeURIComponent(email)}`, { method: 'DELETE' }),
}
