export const WEEKDAYS = ['週一', '週二', '週三', '週四', '週五', '週六', '週日']
export const WEEKDAYS_SHORT = ['一', '二', '三', '四', '五', '六', '日']

function parse(iso: string): Date {
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(y, m - 1, d)
}

export function mondayIndex(iso: string): number {
  return (parse(iso).getDay() + 6) % 7
}

export function formatLong(iso: string): string {
  const d = parse(iso)
  return `${d.getFullYear()}/${String(d.getMonth() + 1).padStart(2, '0')}/${String(d.getDate()).padStart(2, '0')}（${WEEKDAYS_SHORT[mondayIndex(iso)]}）`
}

export function formatEpisode(ep: string): string {
  const m = ep.trim().match(/^(\d+(?:\.\d+)?)\s*(.*)$/)
  if (!m) return ep.trim()
  return `第 ${m[1]} 集${m[2] ? ` ${m[2]}` : ''}`
}

export function formatShort(iso: string): string {
  const d = parse(iso)
  return `${d.getMonth() + 1}/${d.getDate()}`
}
