
export interface ArticleSummary {
  id: number
  date: string
  category: 'international' | 'tech'
  order: number
  title: string
  summary: string
  image_url: string | null
}

export interface Article extends ArticleSummary {
  content: string
  analysis: string
  sources: { name: string; url: string }[]
  prev_id: number | null
  next_id: number | null
  prev_title: string | null
  next_title: string | null
}

export interface NewsDay {
  date: string
  international: ArticleSummary[]
  tech: ArticleSummary[]
}

export interface NewsPage {
  days: NewsDay[]
  page: number
  total_pages: number
}

export interface AnimeCard {
  id: number
  title: string
  latest_episode: string
  last_updated_date: string
  is_tracked: boolean
  is_stale: boolean
  image_url?: string | null
  rating?: number | null
}

export interface AnimeDetail {
  id: number
  title: string
  weekday: number
  latest_episode: string
  last_updated_date: string
  synopsis: string
  official_url: string | null
  image_url: string | null
  premiere_date: string | null
  start_season: string
  is_tracked: boolean
  rating: number | null
  avg_rating: number | null
  rating_count: number
  platforms: { name: string; url: string | null }[]
}

export interface AnimeSearchItem {
  id: number
  title: string
  weekday: number
  latest_episode: string
  last_updated_date: string
  is_tracked: boolean
}

export interface TrackedSeason {
  key: string
  label: string
  months: string
  items: AnimeCard[]
}

export interface Tracked {
  total: number
  seasons: TrackedSeason[]
}

export interface WeekdayColumn {
  weekday: number
  latest_import_date: string | null
  items: AnimeCard[]
}

export interface Schedule {
  today: string
  today_weekday: number
  hide_after_days: number
  columns: WeekdayColumn[]
}

export interface Slide {
  feature: string
  date: string
  heading: string
  lines: string[]
  line_links?: string[]
  image_link?: string | null
  line_images?: (string | null)[]
  line_notes?: string[]
  images?: { url: string; link: string | null }[]
  image_url: string | null
  link: string
}

export interface User {
  email: string
  name: string
  picture: string | null
  is_admin: boolean
}

export interface AllowedEmail {
  email: string
  source: 'admin' | 'list'
  added_by: string
  created_at: string | null
  name: string | null
  last_login_at: string | null
  subscriptions: SubscriptionKind[]
}

export interface AccessRequest {
  email: string
  name: string
  picture: string | null
  attempts: number
  created_at: string
  last_attempt_at: string
}

export interface TakedownForm {
  role: 'owner' | 'agent' | 'other'
  name: string
  email: string
  locations: string
  work: string
  kind: 'article' | 'image' | 'synopsis' | 'other'
  action: 'remove' | 'edit' | 'credit'
  note: string
  confirm: boolean
  website: string
}

export interface TakedownRequest extends Omit<TakedownForm, 'confirm' | 'website'> {
  id: number
  status: 'pending' | 'done'
  created_at: string
  handled_at: string | null
  resolution: string
}

export interface BlockedContent {
  id: number
  kind: 'image' | 'acg' | 'synopsis' | 'news_source'
  value: string
  label: string
  created_at: string
}

export type SubscriptionKind = 'news' | 'anime' | 'acg'

export type AcgKind = 'movie' | 'game' | 'book' | 'event' | 'concert' | 'goods'

export interface AcgItem {
  id: number
  kind: AcgKind
  region: 'tw' | 'jp'
  title: string
  starts_on: string | null
  ends_on: string | null
  sale_on: string | null
  sale_note: string
  date_note: string
  status: 'scheduled' | 'delayed' | 'cancelled'
  location: string
  platforms: string[]
  related: string
  summary: string
  url: string | null
  image_url: string | null
  sources: { name: string; url: string }[]
  is_tracked: boolean
  related_tracked: boolean
}

export interface AcgList {
  today: string
  items: AcgItem[]
}
export type Subscriptions = Record<SubscriptionKind, boolean>

export type AlertLevel = 'critical' | 'error' | 'warning'

export interface Maintenance {
  on: boolean
  reason: string
  since: string | null
}
