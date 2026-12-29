import { createRouter, createWebHistory } from 'vue-router'
import Dashboard from './views/Dashboard.vue'
import Sites from './views/Sites.vue'
import SiteDetail from './views/SiteDetail.vue'
import MapPage from './views/MapPage.vue'
import Data from './views/Data.vue'
import RoutePage from './views/RoutePage.vue'
import EditPage from './views/EditPage.vue'
import AuthPage from './views/AuthPage.vue'
import { auth, initAuth } from './auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', alias: '/sitios', component: Sites },
    { path: '/metricas', component: Dashboard },
    { path: '/sitios/:codigo', component: SiteDetail },
    { path: '/mapa', component: MapPage },
    { path: '/datos', component: Data, meta: { requiresAuth: true } },
    { path: '/desplazamiento', component: RoutePage },
    { path: '/editar', component: EditPage, meta: { requiresAuth: true } },
    { path: '/login', name: 'login', component: AuthPage },
  ],
  scrollBehavior: () => ({ top: 0 }),
})

router.beforeEach(async (to) => {
  if (!to.meta.requiresAuth) return true
  await initAuth()
  if (!auth.user) return { name: 'login', query: { redirect: to.fullPath } }
  if (!auth.authorized) return { name: 'login', query: { redirect: to.fullPath, unauthorized: '1' } }
  return true
})

export default router
