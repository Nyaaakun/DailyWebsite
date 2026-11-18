import type { Article } from '../api/types'

export interface Sentence {
  display: string
  speak: string
}

export type SegmentKind = 'title' | 'content' | 'analysis-heading' | 'analysis'

export interface Segment {
  kind: SegmentKind
  sentences: Sentence[]
}

const END = '。！？!?；;…'
const CLOSE = '」』"”’）)】'
const MAX_LEN = 60

export function paragraphs(text: string): string[] {
  return text.split(/\n\s*\n/).filter((p) => p.trim())
}

function splitLong(s: string): string[] {
  if (s.trim().length <= MAX_LEN) return [s]
  const parts: string[] = []
  let buf = ''
  for (const ch of s) {
    buf += ch
    if ('，,、：:'.includes(ch) && buf.trim().length >= 20) {
      parts.push(buf)
      buf = ''
    }
  }
  if (buf) parts.push(buf)
  return parts
}

export function splitSentences(text: string): Sentence[] {
  const raw: string[] = []
  let buf = ''
  const chars = [...text]
  for (let i = 0; i < chars.length; i++) {
    buf += chars[i]
    const isEnd = END.includes(chars[i]) || chars[i] === '\n'
    if (isEnd) {
      while (i + 1 < chars.length && (CLOSE.includes(chars[i + 1]) || END.includes(chars[i + 1]))) buf += chars[++i]
      while (i + 1 < chars.length && /\s/.test(chars[i + 1])) buf += chars[++i]
      raw.push(buf)
      buf = ''
    }
  }
  if (buf) raw.push(buf)
  return raw
    .flatMap(splitLong)
    .map((display) => ({ display, speak: display.trim() }))
    .filter((s) => s.speak)
}

export function buildSegments(a: Article): Segment[] {
  const segs: Segment[] = [{ kind: 'title', sentences: splitSentences(a.title) }]
  for (const p of paragraphs(a.content)) segs.push({ kind: 'content', sentences: splitSentences(p) })
  segs.push({ kind: 'analysis-heading', sentences: [{ display: '觀點分析', speak: '觀點分析' }] })
  for (const p of paragraphs(a.analysis)) segs.push({ kind: 'analysis', sentences: splitSentences(p) })
  return segs.filter((s) => s.sentences.length)
}
