<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import Icon from './components/Icon.vue'
import Assistant from './components/Assistant.vue'
import { state, setDark, norm } from './store'
import { auth, signOut } from './auth'
const router = useRouter()
const open = ref(false)
const q = ref('')
const searchOpen = ref(false)
const searchWrap = ref(null)
let searchBlurTimer
const installPrompt = ref(null)
const isStandalone = ref(window.matchMedia('(display-mode: standalone)').matches || window.navigator.standalone === true)
const isIOS = /iphone|ipad|ipod/i.test(window.navigator.userAgent)
const canInstall = computed(() => !isStandalone.value && (installPrompt.value || isIOS))
const searchResults = computed(() => {
  const needle = norm(q.value)
  if (!needle) return []
  return state.sites.filter((s) => norm([
    s.codigo, s.sitio, s.municipio, s.departamento, s.direccion, s.nic, s.cod_torrero,
  ].join(' ')).includes(needle)).slice(0, 8)
})
watch(() => state.dark, (d) => { document.documentElement.dataset.theme = d ? 'dark' : 'light' }, { immediate: true })
watch(() => router.currentRoute.value.fullPath, () => { open.value = false })
const onBeforeInstallPrompt = (event) => {
  event.preventDefault()
  installPrompt.value = event
}
const onAppInstalled = () => {
  installPrompt.value = null
  isStandalone.value = true
}
const installApp = async () => {
  if (!installPrompt.value) {
    alert('En iPhone/iPad: abre esta página en Safari, toca Compartir y luego “Agregar a pantalla de inicio”.')
    return
  }
  installPrompt.value.prompt()
  await installPrompt.value.userChoice
  installPrompt.value = null
}
const closeSearchOnOutside = (event) => {
  if (!searchWrap.value?.contains(event.target)) searchOpen.value = false
}
onMounted(() => {
  window.addEventListener('beforeinstallprompt', onBeforeInstallPrompt)
  window.addEventListener('appinstalled', onAppInstalled)
  document.addEventListener('pointerdown', closeSearchOnOutside)
})
onBeforeUnmount(() => {
  clearTimeout(searchBlurTimer)
  window.removeEventListener('beforeinstallprompt', onBeforeInstallPrompt)
  window.removeEventListener('appinstalled', onAppInstalled)
  document.removeEventListener('pointerdown', closeSearchOnOutside)
})
const hideSearchKeyboard = (event) => {
  if (!window.matchMedia('(pointer: coarse)').matches) return
  clearTimeout(searchBlurTimer)
  const input = event.target
  searchBlurTimer = setTimeout(() => {
    if (document.activeElement === input) input.blur()
  }, 1200)
}
const go = () => {
  router.push({ path: '/', query: q.value ? { q: q.value } : {} })
  searchOpen.value = false
}
const selectResult = (s) => {
  q.value = s.codigo
  searchOpen.value = false
  router.push('/sitios/' + s.codigo)
}
const links = [
  { to: '/', icon: 'list', t: 'Sitios', exact: true },
  { to: '/metricas', icon: 'grid', t: 'Métricas' },
  { to: '/mapa', icon: 'map', t: 'Mapa' },
  { to: '/desplazamiento', icon: 'route', t: 'Desplazamiento' },
  { to: '/editar', icon: 'edit', t: 'Editar información' },
  { to: '/datos', icon: 'db', t: 'Datos y Excel' },
]
const visibleLinks = computed(() => links.filter((link) =>
  !['/datos', '/editar'].includes(link.to) || auth.authorized
))
const isActive = (link) => {
  const path = router.currentRoute.value.path
  if (link.to === '/') return path === '/' || path.startsWith('/sitios')
  if (link.exact) return path === link.to
  return path.startsWith(link.to)
}
const login = () => router.push('/login')
const logout = async () => {
  await signOut()
  router.push('/')
}
</script>
<template>
  <div class="shell">
    <aside class="side" :class="{ open }">
      <div class="brand">
        <img class="dark-logo" src="/wom-logo.png" alt="WOM" />
        <small>Consulta<br />de sitios</small>
      </div>
      <nav class="nav">
        <div class="nav-t">INICIO</div>
        <RouterLink v-for="l in visibleLinks.slice(0, 1)" :key="l.to" :to="l.to" :class="{ on: isActive(l) }"><Icon :name="l.icon" />{{ l.t }}</RouterLink>
        <div class="nav-t">GESTIÓN</div>
        <RouterLink v-for="l in visibleLinks.slice(1)" :key="l.to" :to="l.to" :class="{ on: isActive(l) }"><Icon :name="l.icon" />{{ l.t }}</RouterLink>
      </nav>
      <div class="side-foot">
        <b>Consulta de sitios</b>
        <p class="sub">Busca, revisa y planifica desplazamientos.</p>
        <button v-if="auth.user" class="btn sm auth-side" @click="logout">Cerrar sesión</button>
        <button v-else class="btn sm auth-side" @click="login">Iniciar sesión</button>
        <button v-if="canInstall" class="btn sm install-side" @click="installApp"><Icon name="down" :size="15" />Descargar app</button>
      </div>
    </aside>
    <div class="main">
      <header class="top">
        <button class="icon-btn burger" @click="open = !open"><Icon name="menu" /></button>
        <div ref="searchWrap" class="search-wrap">
          <div class="search">
            <Icon name="search" :size="18" />
            <input v-model="q" placeholder="Buscar sitio, código, NIC…" @focus="searchOpen = true" @input="searchOpen = true; hideSearchKeyboard($event)" @keyup.enter="go" @keyup.esc="searchOpen = false" />
            <button v-if="q" type="button" class="search-clear" aria-label="Limpiar búsqueda" @mousedown.prevent @click="q = ''; searchOpen = false">×</button>
          </div>
          <div v-if="searchOpen && q && searchResults.length" class="search-results">
            <button v-for="s in searchResults" :key="s.codigo" class="search-result" @mousedown.prevent @click="selectResult(s)">
              <span><b>{{ s.sitio }}</b><small>{{ s.codigo }} · {{ s.municipio || 'Sin municipio' }} · {{ s.departamento || 'Sin departamento' }}</small></span>
              <span class="search-result-meta"><small>{{ s.tecnico || 'Sin técnico' }}</small><small>{{ s.insp_estado || 'Pendiente' }}</small></span>
            </button>
          </div>
          <div v-if="searchOpen && q && !searchResults.length" class="search-results search-empty">Sin sitios encontrados</div>
        </div>
        <button class="icon-btn" :title="state.dark ? 'Modo claro' : 'Modo oscuro'" @click="setDark(!state.dark)"><Icon :name="state.dark ? 'sun' : 'moon'" /></button>
        <img class="avatar" src="/wom-circle.png" alt="WOM" />
      </header>
      <div v-if="!state.loaded" class="card">Cargando sitios…</div>
      <RouterView v-else />
    </div>
    <div v-if="state.saveError" class="toast">No se pudo guardar en el navegador. Exporta el Excel para no perder cambios.</div>
  </div>
  <button v-if="canInstall" class="install-fab" aria-label="Instalar aplicación" title="Instalar aplicación" @click="installApp">
    <Icon name="down" :size="22" />
  </button>
  <Assistant v-if="state.loaded" :sites="state.sites" />
</template>
