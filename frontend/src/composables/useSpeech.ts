import { reactive } from 'vue'
import { api } from '../api/client'
import type { Article } from '../api/types'
import { router } from '../router'
import { buildSegments, type Segment } from '../utils/segments'


export const SPEEDS = [0.75, 1, 1.25, 1.5, 1.75, 2]

function load<T>(key: string, fallback: T): T {
  try {
    const v = localStorage.getItem(key)
    return v === null ? fallback : (JSON.parse(v) as T)
  } catch {
    return fallback
  }
}
function save(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch {}
}

const supported = typeof window !== 'undefined' && 'speechSynthesis' in window

export const speech = reactive({
  supported,
  active: false,
  playing: false,
  loadingNext: false,
  error: null as string | null,
  voiceName: '',
  article: null as Article | null,
  segments: [] as Segment[],
  seg: 0,
  sent: 0,
  rate: load('speech-rate', 1),
  continuous: load('speech-continuous', true),
})

const EFFECT_VOICES = /\b(shelley|sandy|eddy|flo|grandma|grandpa|reed|rocko)\b/i

const isChinese = (v: SpeechSynthesisVoice) => v.lang.toLowerCase().replace('_', '-').startsWith('zh')

function pickVoice(): SpeechSynthesisVoice | null {
  const score = (v: SpeechSynthesisVoice) => {
    const lang = v.lang.toLowerCase().replace('_', '-')
    let s = 0
    if (lang === 'zh-tw') s += 100
    else if (lang.startsWith('zh-hant')) s += 90
    else if (lang === 'zh-hk') s += 50
    else if (lang.startsWith('zh')) s += 40
    else return -1
    if (v.default) s += 200
    if (/natural|online|neural/i.test(v.name)) s += 20
    if (/enhanced|premium|進階|高品質|增強/i.test(v.name)) s += 30
    if (/美佳|meijia|mei-jia/i.test(v.name)) s += 10
    if (EFFECT_VOICES.test(v.name)) s -= 80
    return s
  }
  const voices = window.speechSynthesis.getVoices().filter((v) => score(v) >= 0)
  return voices.sort((a, b) => score(b) - score(a))[0] ?? null
}

let generation = 0
let current: SpeechSynthesisUtterance | null = null

function speakCurrent() {
  const synth = window.speechSynthesis
  synth.cancel()
  const my = ++generation
  const sentence = speech.segments[speech.seg]?.sentences[speech.sent]
  if (!sentence) return finishArticle()

  const u = new SpeechSynthesisUtterance(sentence.speak)
  u.lang = 'zh-TW'
  const v = pickVoice()
  if (v) u.voice = v
  speech.voiceName = v ? `${v.name}（${v.lang}${v.default ? '・系統預設' : ''}）` : '未指定（由瀏覽器決定）'
  u.rate = speech.rate
  u.onend = () => my === generation && advance()
  u.onerror = (e) => {
    if (my !== generation || e.error === 'interrupted' || e.error === 'canceled') return
    pause()
    speech.error = `朗讀發生錯誤（${e.error}），請再試一次。`
  }
  current = u
  synth.speak(u)
}

function advance() {
  const seg = speech.segments[speech.seg]
  if (seg && speech.sent + 1 < seg.sentences.length) speech.sent++
  else {
    speech.seg++
    speech.sent = 0
  }
  speakCurrent()
}

async function switchTo(id: number, autoplay: boolean): Promise<boolean> {
  const from = speech.article
  if (!from) return false
  const my = ++generation
  window.speechSynthesis.cancel()
  speech.loadingNext = true
  try {
    const next = await api.article(id)
    if (speech.article !== from) return true
    if (my !== generation) autoplay = false
    if (router.currentRoute.value.path === `/news/${from.id}`) router.push(`/news/${next.id}`)
    if (autoplay) start(next)
    else loadArticle(next)
    return true
  } catch {
    return false
  } finally {
    speech.loadingNext = false
  }
}

async function finishArticle() {
  const id = speech.article?.next_id
  if (speech.continuous && id && (await switchTo(id, true))) return
  stopAtEnd()
}

function stopAtEnd() {
  generation++
  speech.playing = false
  speech.seg = 0
  speech.sent = 0
}

const NO_VOICE =
  '這個裝置沒有中文語音，無法朗讀。請到系統設定安裝「中文（台灣）」語音後重新整理頁面。'

const voicesReady: Promise<void> = supported
  ? new Promise((resolve) => {
      if (window.speechSynthesis.getVoices().length) return resolve()
      window.speechSynthesis.addEventListener?.('voiceschanged', () => resolve(), { once: true })
      setTimeout(resolve, 2000)
    })
  : Promise.resolve()

function hasChineseVoice() {
  const voices = window.speechSynthesis.getVoices()
  return voices.length === 0 || voices.some(isChinese)
}

async function beginSpeaking() {
  if (window.speechSynthesis.getVoices().length === 0) {
    const my = generation
    await voicesReady
    if (my !== generation) return
  }
  if (!hasChineseVoice()) {
    pause()
    speech.error = NO_VOICE
    return
  }
  speech.playing = true
  speakCurrent()
}

function loadArticle(article: Article, seg = 0, sent = 0) {
  speech.article = article
  speech.segments = buildSegments(article)
  speech.seg = seg
  speech.sent = sent
  speech.active = true
  speech.playing = false
  speech.error = null
}

export function start(article: Article, seg = 0, sent = 0) {
  if (!supported) return
  loadArticle(article, seg, sent)
  generation++
  beginSpeaking()
}

export function pause() {
  generation++
  window.speechSynthesis.cancel()
  speech.playing = false
}

export function resume() {
  if (!speech.article) return
  speech.error = null
  generation++
  beginSpeaking()
}

export function toggle() {
  speech.playing ? pause() : resume()
}

export function nextParagraph() {
  if (speech.seg + 1 >= speech.segments.length) {
    if (speech.playing) {
      speech.seg = speech.segments.length
      speakCurrent()
    }
    return
  }
  speech.seg++
  speech.sent = 0
  if (speech.playing) speakCurrent()
}

export function prevParagraph() {
  if (speech.sent === 0 && speech.seg > 0) speech.seg--
  speech.sent = 0
  if (speech.playing) speakCurrent()
}

export function nextArticle() {
  const id = speech.article?.next_id
  if (id) switchTo(id, speech.playing)
}

export function prevArticle() {
  const id = speech.article?.prev_id
  if (id) switchTo(id, speech.playing)
}

export function setRate(rate: number) {
  speech.rate = rate
  save('speech-rate', rate)
  if (speech.playing) speakCurrent()
}

export function setContinuous(on: boolean) {
  speech.continuous = on
  save('speech-continuous', on)
}

export function close() {
  if (speech.playing) pause()
  speech.active = false
  speech.article = null
  speech.segments = []
}

export function isCurrent(articleId: number, seg: number, sent: number) {
  return speech.active && speech.article?.id === articleId && speech.seg === seg && speech.sent === sent
}
