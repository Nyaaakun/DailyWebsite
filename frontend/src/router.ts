import { createRouter, createWebHistory } from 'vue-router'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: () => import('./pages/Home.vue') },
    { path: '/news', component: () => import('./pages/NewsList.vue') },
    { path: '/news/:id', component: () => import('./pages/NewsDetail.vue') },
    { path: '/anime', component: () => import('./pages/AnimeSchedule.vue'), meta: { wide: true } },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
  scrollBehavior: (_to, _from, saved) => saved ?? { top: 0 },
})
