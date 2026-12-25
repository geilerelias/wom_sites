import { createRouter, createWebHistory } from 'vue-router'
import Dashboard from './views/Dashboard.vue'
import Sites from './views/Sites.vue'
import SiteDetail from './views/SiteDetail.vue'
import MapPage from './views/MapPage.vue'
import Data from './views/Data.vue'
import RoutePage from './views/RoutePage.vue'
import EditPage from './views/EditPage.vue'
export default createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: Dashboard },
    { path: '/sitios', component: Sites },
    { path: '/sitios/:codigo', component: SiteDetail },
    { path: '/mapa', component: MapPage },
    { path: '/datos', component: Data },
    { path: '/desplazamiento', component: RoutePage },
    { path: '/editar', component: EditPage },
  ],
  scrollBehavior: () => ({ top: 0 }),
})
