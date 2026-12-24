import { ref } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import { loadUser } from './composables/useAuth'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', component: () => import('./pages/Login.vue'), meta: { public: true } },
    { path: '/maintenance', component: () => import('./pages/Maintenance.vue'), meta: { public: true } },
    { path: '/privacy', component: () => import('./pages/Privacy.vue'), meta: { public: true } },
    { path: '/copyright', component: () => import('./pages/Copyright.vue'), meta: { public: true } },
    { path: '/', component: () => import('./pages/Home.vue') },
    { path: '/news', component: () => import('./pages/NewsList.vue') },
    { path: '/news/:id', component: () => import('./pages/NewsDetail.vue') },
    { path: '/anime', component: () => import('./pages/AnimeSchedule.vue'), meta: { wide: true } },
    { path: '/acg', component: () => import('./pages/Acg.vue') },
    { path: '/account', component: () => import('./pages/Account.vue') },
    { path: '/account/subscriptions', component: () => import('./pages/Subscriptions.vue') },
    { path: '/account/guide', component: () => import('./pages/Guide.vue') },
    { path: '/account/feedback', component: () => import('./pages/Feedback.vue') },
    { path: '/account/delete', component: () => import('./pages/DeleteAccount.vue') },
    { path: '/admin', component: () => import('./pages/Admin.vue'), meta: { admin: true } },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
  scrollBehavior(to, from, saved) {
    if (saved) return saved
    // Opening or closing a detail card only changes ?id= on the same page: stay where you were.
    const others = (q: typeof to.query) => JSON.stringify({ ...q, id: undefined })
    if (to.path === from.path && to.query.id !== from.query.id && others(to.query) === others(from.query)) return false
    return { top: 0 }
  },
})

// True while a page change is waiting (usually for the page's code to download); drives the top progress bar.
export const navigating = ref(false)
router.beforeEach(() => {
  navigating.value = true
})
router.afterEach(() => {
  navigating.value = false
})

// After a new deploy, the old page files are gone, so opening a page not yet loaded fails and the click seems
// to do nothing. Load the new version of the site instead (once per page, so a real outage cannot loop).
function reloadInto(path: string) {
  const key = `reloaded:${path}`
  if (sessionStorage.getItem(key)) return false
  sessionStorage.setItem(key, '1')
  window.location.assign(path)
  return true
}
const isChunkError = (e: unknown) =>
  e instanceof Error && /dynamically imported module|Importing a module script failed|Failed to fetch|error loading dynamically/i.test(e.message)
router.onError((e, to) => {
  navigating.value = false
  if (isChunkError(e)) reloadInto(to.fullPath)
})
window.addEventListener('vite:preloadError', (e) => {
  if (reloadInto(window.location.pathname + window.location.search)) e.preventDefault()
})
router.afterEach(() => {
  // A page that opened fine clears its flag, so a later deploy can reload it again.
  setTimeout(() => sessionStorage.removeItem(`reloaded:${router.currentRoute.value.fullPath}`), 3000)
})

// Once the first page is up, quietly download the other main pages so switching to them is instant.
router.isReady().then(() => {
  const idle = window.requestIdleCallback ?? ((cb: () => void) => setTimeout(cb, 1500))
  idle(() => {
    for (const r of router.getRoutes()) {
      const load = r.components?.default
      if (!r.meta.public && !r.meta.admin && typeof load === 'function') (load as () => Promise<unknown>)().catch(() => {})
    }
  })
})

router.beforeEach(async (to) => {
  const u = await loadUser()
  if (to.meta.public) return u && to.path === '/login' ? safeNext(to.query.next) : true
  if (!u) return { path: '/login', query: { next: to.fullPath } }
  if (to.meta.admin && !u.is_admin) return '/'
})

function safeNext(next: unknown) {
  return typeof next === 'string' && next.startsWith('/') && !next.startsWith('//') ? next : '/'
}
