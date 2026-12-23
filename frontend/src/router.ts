import { createRouter, createWebHistory } from 'vue-router'
import { loadUser } from './composables/useAuth'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', component: () => import('./pages/Login.vue'), meta: { public: true } },
    { path: '/maintenance', component: () => import('./pages/Maintenance.vue'), meta: { public: true } },
    { path: '/privacy', component: () => import('./pages/Privacy.vue'), meta: { public: true } },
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

router.beforeEach(async (to) => {
  const u = await loadUser()
  if (to.meta.public) return u && to.path === '/login' ? safeNext(to.query.next) : true
  if (!u) return { path: '/login', query: { next: to.fullPath } }
  if (to.meta.admin && !u.is_admin) return '/'
})

function safeNext(next: unknown) {
  return typeof next === 'string' && next.startsWith('/') && !next.startsWith('//') ? next : '/'
}
