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

// Short episode label: "12" → "第 12 集", "12 (完)" → "第 12 集 完".
// Notes like "（通算第24話）" or "（集數未確認）" are dropped; an unknown episode ("?" or empty) gives "".
export function formatEpisode(ep: string | null | undefined): string {
  const text = (ep ?? '')
    .replace(/[（(][^）)]*(通算|未確認)[^）)]*[）)]/g, '')
    .trim()
  if (!text || /^[?？]+$/.test(text)) return ''
  const m = text.match(/^(\d+(?:\.\d+)?)\s*(.*)$/)
  if (!m) return text
  const rest = m[2].replace(/^[（(]\s*完\s*[）)]$/, '完').trim()
  return `第 ${m[1]} 集${rest ? ` ${rest}` : ''}`
}

export function formatShort(iso: string): string {
  const d = parse(iso)
  return `${d.getMonth() + 1}/${d.getDate()}`
}
