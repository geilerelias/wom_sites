<script setup>
import { computed, ref, watch } from 'vue'
import { toPng } from 'html-to-image'
import SiteMap from '../components/SiteMap.vue'
import Icon from '../components/Icon.vue'
import { state, norm } from '../store'

const originCode = ref('')
const destinationCode = ref('')
const originQuery = ref('')
const destinationQuery = ref('')
const originOpen = ref(false)
const destinationOpen = ref(false)
const originCustom = ref(null)
const destinationCustom = ref(null)
const mode = ref('driving')
const routePoints = ref([])
const distanceKm = ref(0)
const durationMinutes = ref(0)
const calculating = ref(false)
const exporting = ref(false)
const routeError = ref('')
const mapPickHint = ref('')
const mapWrap = ref(null)

const validSites = computed(() => state.sites.filter((s) => s.lat != null && s.lng != null))
const origin = computed(() => originCustom.value || validSites.value.find((s) => s.codigo === originCode.value))
const destination = computed(() => destinationCustom.value || validSites.value.find((s) => s.codigo === destinationCode.value))
const canCalculate = computed(() => {
  if (!origin.value || !destination.value) return false
  return Math.abs(origin.value.lat - destination.value.lat) > 0.000001 ||
    Math.abs(origin.value.lng - destination.value.lng) > 0.000001
})
const modeLabel = computed(() => ({ driving: 'Carro', biking: 'Bici', walking: 'A pie' })[mode.value])
const originResults = computed(() => searchSites(originQuery.value))
const destinationResults = computed(() => searchSites(destinationQuery.value))

watch([originCode, destinationCode, mode, originCustom, destinationCustom], () => {
  routePoints.value = []
  distanceKm.value = 0
  durationMinutes.value = 0
  routeError.value = ''
  mapPickHint.value = ''
})

function siteLabel(s) {
  return `${s.codigo} · ${s.sitio} · ${s.municipio || 'Sin municipio'} · ${s.departamento || 'Sin departamento'}`
}

function searchSites(query) {
  const needle = norm(query)
  return validSites.value.filter((s) => {
    if (!needle) return true
    return norm([
      s.codigo, s.sitio, s.municipio, s.departamento, s.direccion, s.nic, s.tecnico,
    ].join(' ')).includes(needle)
  }).slice(0, 8)
}

function selectSite(kind, site) {
  if (kind === 'origin') {
    originCode.value = site.codigo
    originCustom.value = null
    originQuery.value = siteLabel(site)
    originOpen.value = false
  } else {
    destinationCode.value = site.codigo
    destinationCustom.value = null
    destinationQuery.value = siteLabel(site)
    destinationOpen.value = false
  }
}

function setCustomPoint(kind, point, label, code) {
  const custom = {
    ...point,
    codigo: code,
    sitio: label,
    municipio: '',
    departamento: '',
    tecnico: '',
  }
  if (kind === 'origin') {
    originCode.value = ''
    originCustom.value = custom
    originQuery.value = label
    originOpen.value = false
  } else {
    destinationCode.value = ''
    destinationCustom.value = custom
    destinationQuery.value = label
    destinationOpen.value = false
  }
}

function useLocation(kind) {
  if (!navigator.geolocation) {
    routeError.value = 'Este navegador no permite obtener la ubicación.'
    return
  }
  navigator.geolocation.getCurrentPosition(
    (p) => setCustomPoint(kind, {
      lat: +p.coords.latitude.toFixed(6),
      lng: +p.coords.longitude.toFixed(6),
    }, 'Mi ubicación', 'MI UBICACIÓN'),
    () => { routeError.value = 'No se pudo obtener tu ubicación.' },
    { enableHighAccuracy: true },
  )
}

function pickMap(kind) {
  mapPickHint.value = kind === 'origin'
    ? 'Haz clic en el mapa para seleccionar el punto de origen.'
    : 'Haz clic en el mapa para seleccionar el punto de destino.'
  routeError.value = ''
  originOpen.value = false
  destinationOpen.value = false
  mapPickHint.value = kind
}

function onMapPoint(point) {
  if (!mapPickHint.value) return
  setCustomPoint(mapPickHint.value, point, 'Punto seleccionado en el mapa', 'PUNTO MAPA')
  mapPickHint.value = ''
}

function onQueryInput(kind) {
  if (kind === 'origin') {
    originCode.value = ''
    originCustom.value = null
  } else {
    destinationCode.value = ''
    destinationCustom.value = null
  }
}

function clearQuery(kind) {
  if (kind === 'origin') {
    originQuery.value = ''
    originCode.value = ''
    originCustom.value = null
    originOpen.value = true
  } else {
    destinationQuery.value = ''
    destinationCode.value = ''
    destinationCustom.value = null
    destinationOpen.value = true
  }
}

function formatDuration(minutes) {
  if (!minutes) return '0 min'
  const h = Math.floor(minutes / 60)
  const m = Math.round(minutes % 60)
  return h ? `${h} h ${m} min` : `${m} min`
}

async function calculate() {
  if (!canCalculate.value) return
  calculating.value = true
  routeError.value = ''
  routePoints.value = []
  distanceKm.value = 0
  durationMinutes.value = 0

  const profile = mode.value === 'driving' ? 'driving' : mode.value === 'biking' ? 'bike' : 'foot'
  const host = mode.value === 'driving'
    ? 'https://router.project-osrm.org'
    : `https://routing.openstreetmap.de/routed-${profile}`
  const coords = `${origin.value.lng},${origin.value.lat};${destination.value.lng},${destination.value.lat}`
  const url = `${host}/route/v1/driving/${coords}?overview=full&geometries=geojson&steps=false`

  try {
    const response = await fetch(url)
    if (!response.ok) throw new Error(`Servicio de rutas: ${response.status}`)
    const data = await response.json()
    if (data.code !== 'Ok' || !data.routes?.[0]) throw new Error('No se encontró una ruta')
    const route = data.routes[0]
    routePoints.value = route.geometry.coordinates.map(([lng, lat]) => [lat, lng])
    distanceKm.value = route.distance / 1000
    durationMinutes.value = route.duration / 60
  } catch (error) {
    routeError.value = error.message || 'No se pudo calcular la ruta'
  } finally {
    calculating.value = false
  }
}

async function exportImage() {
  if (!mapWrap.value || exporting.value) return
  exporting.value = true
  routeError.value = ''
  try {
    const dataUrl = await toPng(mapWrap.value, {
      cacheBust: true,
      pixelRatio: 2,
      backgroundColor: '#ffffff',
    })
    const link = document.createElement('a')
    link.download = `ruta-${origin.value?.codigo || 'origen'}-${destination.value?.codigo || 'destino'}.png`
    link.href = dataUrl
    link.click()
  } catch {
    routeError.value = 'No se pudo exportar la imagen. Espera a que carguen las rutas del mapa e intenta de nuevo.'
  } finally {
    exporting.value = false
  }
}
</script>

<template>
  <div class="card route-page">
    <div class="row sp wrap">
      <div>
        <h2>Desplazamiento a sitio</h2>
        <p class="sub">Selecciona el sitio de origen y el sitio de destino para calcular la ruta.</p>
      </div>
      <button class="btn primary" :disabled="!routePoints.length || exporting" @click="exportImage">
        <Icon name="down" :size="16" />{{ exporting ? 'Exportando…' : 'Exportar imagen' }}
      </button>
    </div>

    <div class="route-controls">
      <div class="field route-search-field">
        <label>Desde (origen)</label>
        <div class="input-clear">
          <input v-model="originQuery" class="inp" placeholder="Escribe código, sitio, municipio…" @focus="originOpen = true" @input="originOpen = true; onQueryInput('origin')" @blur="originOpen = false" />
          <button v-if="originQuery" type="button" class="input-clear-btn" aria-label="Limpiar origen" @mousedown.prevent @click="clearQuery('origin')">×</button>
        </div>
        <div v-if="originOpen" class="route-search-results">
          <button class="route-search-action" @mousedown.prevent @click="useLocation('origin')"><Icon name="locate" :size="15" />Mi ubicación</button>
          <button class="route-search-action" @mousedown.prevent @click="pickMap('origin')"><Icon name="map" :size="15" />Seleccionar punto en el mapa</button>
          <button v-for="s in originResults" :key="s.codigo" class="route-search-result" @mousedown.prevent @click="selectSite('origin', s)">
            <b>{{ s.sitio }}</b><small>{{ s.codigo }} · {{ s.municipio || 'Sin municipio' }} · {{ s.departamento || 'Sin departamento' }}</small><small>{{ s.tecnico || 'Sin técnico' }} · {{ s.insp_estado || 'Pendiente' }}</small>
          </button>
          <div v-if="!originResults.length" class="route-search-empty">Sin sitios encontrados</div>
        </div>
      </div>
      <div class="field route-search-field">
        <label>Hasta (destino)</label>
        <div class="input-clear">
          <input v-model="destinationQuery" class="inp" placeholder="Escribe código, sitio, municipio…" @focus="destinationOpen = true" @input="destinationOpen = true; onQueryInput('destination')" @blur="destinationOpen = false" />
          <button v-if="destinationQuery" type="button" class="input-clear-btn" aria-label="Limpiar destino" @mousedown.prevent @click="clearQuery('destination')">×</button>
        </div>
        <div v-if="destinationOpen" class="route-search-results">
          <button class="route-search-action" @mousedown.prevent @click="useLocation('destination')"><Icon name="locate" :size="15" />Mi ubicación</button>
          <button class="route-search-action" @mousedown.prevent @click="pickMap('destination')"><Icon name="map" :size="15" />Seleccionar punto en el mapa</button>
          <button v-for="s in destinationResults" :key="s.codigo" class="route-search-result" @mousedown.prevent @click="selectSite('destination', s)">
            <b>{{ s.sitio }}</b><small>{{ s.codigo }} · {{ s.municipio || 'Sin municipio' }} · {{ s.departamento || 'Sin departamento' }}</small><small>{{ s.tecnico || 'Sin técnico' }} · {{ s.insp_estado || 'Pendiente' }}</small>
          </button>
          <div v-if="!destinationResults.length" class="route-search-empty">Sin sitios encontrados</div>
        </div>
      </div>
      <div class="field">
        <label>Medio de desplazamiento</label>
        <div class="route-modes">
          <button :class="{ on: mode === 'driving' }" @click="mode = 'driving'">Carro</button>
          <button :class="{ on: mode === 'biking' }" @click="mode = 'biking'">Bici</button>
          <button :class="{ on: mode === 'walking' }" @click="mode = 'walking'">A pie</button>
        </div>
      </div>
      <button class="btn primary route-action" :disabled="!canCalculate || calculating" @click="calculate">
        <Icon name="route" :size="16" />{{ calculating ? 'Calculando…' : 'Trazar ruta' }}
      </button>
    </div>

    <div v-if="routeError" class="route-error">{{ routeError }}</div>
    <div v-if="mapPickHint" class="route-map-hint">{{ mapPickHint === 'origin' ? 'Haz clic en el mapa para seleccionar el origen.' : 'Haz clic en el mapa para seleccionar el destino.' }}</div>

    <div ref="mapWrap" class="route-map-wrap">
      <SiteMap
        :sites="validSites"
        :route="routePoints"
        :origin="origin"
        :destination="destination"
        fit-route
        @map-point="onMapPoint"
      />
      <div v-if="routePoints.length" class="route-summary">
        <div><small>RUTA {{ modeLabel.toUpperCase() }}</small><b>{{ distanceKm.toFixed(1) }} km</b></div>
        <div><small>TIEMPO ESTIMADO</small><b>{{ formatDuration(durationMinutes) }}</b></div>
        <div class="route-codes"><span>A · {{ origin.codigo }}</span><span>B · {{ destination.codigo }}</span></div>
      </div>
    </div>
  </div>
</template>
