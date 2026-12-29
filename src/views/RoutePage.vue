<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { toPng } from 'html-to-image'
import SiteMap from '../components/SiteMap.vue'
import Icon from '../components/Icon.vue'
import { state, norm } from '../store'

const originCode = ref('')
const stopCode = ref('')
const destinationCode = ref('')
const originQuery = ref('')
const stopQuery = ref('')
const destinationQuery = ref('')
const originOpen = ref(false)
const stopOpen = ref(false)
const stopPlaceResults = ref([])
const stopSearching = ref(false)
const destinationOpen = ref(false)
const originCustom = ref(null)
const stopCustom = ref(null)
const destinationCustom = ref(null)
const mode = ref('driving')
const routePoints = ref([])
const routeOptions = ref([])
const selectedRouteIndex = ref(0)
const distanceKm = ref(0)
const durationMinutes = ref(0)
const calculating = ref(false)
const exporting = ref(false)
const exportTimestamp = ref('')
const routeError = ref('')
const mapPickHint = ref('')
const mapWrap = ref(null)
const mapRef = ref(null)
const mapSnapshot = ref('')
const mapSnapshotMarkers = ref([])
const route = useRoute()
let stopSearchTimer
let stopSearchController
let searchBlurTimer

const validSites = computed(() => state.sites.filter((s) => s.lat != null && s.lng != null))
const origin = computed(() => originCustom.value || validSites.value.find((s) => s.codigo === originCode.value))
const stop = computed(() => stopCustom.value || validSites.value.find((s) => s.codigo === stopCode.value))
const destination = computed(() => destinationCustom.value || validSites.value.find((s) => s.codigo === destinationCode.value))
const canCalculate = computed(() => {
  if (!origin.value || !destination.value) return false
  return Math.abs(origin.value.lat - destination.value.lat) > 0.000001 ||
    Math.abs(origin.value.lng - destination.value.lng) > 0.000001
})
const modeIcon = computed(() => ({ driving: 'car', biking: 'bike', walking: 'walk' })[mode.value])
const originResults = computed(() => searchSites(originQuery.value))
const stopResults = computed(() => searchSites(stopQuery.value))
const destinationResults = computed(() => searchSites(destinationQuery.value))
const googleMapsUrl = computed(() => {
  if (!origin.value || !destination.value) return ''
  const params = new URLSearchParams({
    api: '1',
    origin: `${origin.value.lat},${origin.value.lng}`,
    destination: `${destination.value.lat},${destination.value.lng}`,
    travelmode: mode.value === 'biking' ? 'bicycling' : mode.value === 'walking' ? 'walking' : 'driving',
  })
  if (stop.value) params.set('waypoints', `${stop.value.lat},${stop.value.lng}`)
  return `https://www.google.com/maps/dir/?${params}`
})

watch([originCode, stopCode, destinationCode, mode, originCustom, stopCustom, destinationCustom], () => {
  routePoints.value = []
  routeOptions.value = []
  selectedRouteIndex.value = 0
  distanceKm.value = 0
  durationMinutes.value = 0
  routeError.value = ''
  mapPickHint.value = ''
})

watch([() => route.query.hasta, validSites], ([code, sites]) => {
  if (typeof code !== 'string' || !code) return
  const site = sites.find((s) => s.codigo === code)
  if (site) selectSite('destination', site)
}, { immediate: true })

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
  } else if (kind === 'stop') {
    stopCode.value = site.codigo
    stopCustom.value = null
    stopQuery.value = siteLabel(site)
    stopOpen.value = false
  } else {
    destinationCode.value = site.codigo
    destinationCustom.value = null
    destinationQuery.value = siteLabel(site)
    destinationOpen.value = false
  }
}

function selectPlace(place) {
  setCustomPoint('stop', {
    lat: +place.lat,
    lng: +place.lon,
  }, place.name || place.display_name, 'LUGAR')
  stopPlaceResults.value = []
}

async function searchStopPlace(query = stopQuery.value) {
  clearTimeout(stopSearchTimer)
  stopSearchController?.abort()
  stopPlaceResults.value = []
  const needle = query.trim()
  if (needle.length < 3) {
    stopSearching.value = false
    return
  }
  stopSearching.value = true
  stopSearchTimer = setTimeout(async () => {
    stopSearchController = new AbortController()
    try {
      const params = new URLSearchParams({
        q: `${needle}, La Guajira, Colombia`,
        format: 'jsonv2',
        limit: '5',
        countrycodes: 'co',
        'accept-language': 'es',
      })
      const response = await fetch(`https://nominatim.openstreetmap.org/search?${params}`, {
        signal: stopSearchController.signal,
      })
      if (!response.ok) throw new Error(`Búsqueda de lugares: ${response.status}`)
      stopPlaceResults.value = await response.json()
    } catch (error) {
      if (error.name !== 'AbortError') {
        routeError.value = error.message || 'No se pudo buscar el lugar.'
      }
    } finally {
      stopSearching.value = false
    }
  }, 450)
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
  } else if (kind === 'stop') {
    stopCode.value = ''
    stopCustom.value = custom
    stopQuery.value = label
    stopOpen.value = false
  } else {
    destinationCode.value = ''
    destinationCustom.value = custom
    destinationQuery.value = label
    destinationOpen.value = false
  }
}

async function useLocation(kind) {
  routeError.value = ''
  if (!navigator.geolocation) {
    routeError.value = 'Este navegador no ofrece geolocalización. Prueba con un navegador moderno y una conexión HTTPS.'
    return
  }
  if (!window.isSecureContext) {
    routeError.value = 'El navegador solo permite compartir la ubicación en HTTPS o en localhost.'
    return
  }
  if (navigator.permissions?.query) {
    try {
      const permission = await navigator.permissions.query({ name: 'geolocation' })
      if (permission.state === 'denied') {
        routeError.value = 'Permiso de ubicación bloqueado. Abre los permisos del sitio junto a la dirección, cambia Ubicación a Permitir y vuelve a intentarlo.'
        return
      }
    } catch (error) {
      if (error.name !== 'NotSupportedError' && error.name !== 'TypeError') {
        routeError.value = `No se pudo comprobar el permiso de ubicación: ${error.message}`
        return
      }
    }
  }
  try {
    navigator.geolocation.getCurrentPosition(
      (position) => setCustomPoint(kind, {
        lat: +position.coords.latitude.toFixed(6),
        lng: +position.coords.longitude.toFixed(6),
      }, 'Mi ubicación', 'MI UBICACIÓN'),
      (error) => {
        if (error.code === 1) {
          routeError.value = 'Permiso de ubicación bloqueado. En los permisos del sitio, cambia Ubicación a Permitir y vuelve a intentarlo.'
        } else if (error.code === 2) {
          routeError.value = 'El dispositivo no pudo determinar la ubicación. Revisa los permisos del sitio, activa los servicios de ubicación/GPS y comprueba la señal.'
        } else if (error.code === 3) {
          routeError.value = 'Se agotó el tiempo para obtener la ubicación. Permite la ubicación en el navegador, activa el GPS y comprueba la señal antes de volver a intentarlo.'
        } else {
          routeError.value = `No se pudo obtener la ubicación${error.message ? `: ${error.message}` : '.'}`
        }
      },
      { enableHighAccuracy: true, timeout: 15000, maximumAge: 60000 },
    )
  } catch (error) {
    routeError.value = `No se pudo solicitar la ubicación: ${error.message}`
  }
}

function pickMap(kind) {
  mapPickHint.value = kind === 'origin'
    ? 'Haz clic en el mapa para seleccionar el punto de origen.'
    : kind === 'stop'
      ? 'Haz clic en el mapa para seleccionar la parada.'
      : 'Haz clic en el mapa para seleccionar el punto de destino.'
  routeError.value = ''
  originOpen.value = false
  stopOpen.value = false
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
  } else if (kind === 'stop') {
    stopCode.value = ''
    stopCustom.value = null
    stopPlaceResults.value = []
    searchStopPlace()
  } else {
    destinationCode.value = ''
    destinationCustom.value = null
  }
}

function hideSearchKeyboard(event) {
  if (!window.matchMedia('(pointer: coarse)').matches) return
  clearTimeout(searchBlurTimer)
  const input = event.target
  searchBlurTimer = setTimeout(() => {
    if (document.activeElement === input) input.blur()
  }, 1200)
}

function openSearch(kind) {
  originOpen.value = kind === 'origin'
  stopOpen.value = kind === 'stop'
  destinationOpen.value = kind === 'destination'
}

function closeSearchOnOutside(event) {
  if (event.target instanceof Element && event.target.closest('.route-search-field')) return
  originOpen.value = false
  stopOpen.value = false
  destinationOpen.value = false
}

function clearQuery(kind) {
  if (kind === 'origin') {
    originQuery.value = ''
    originCode.value = ''
    originCustom.value = null
    originOpen.value = true
  } else if (kind === 'stop') {
    stopQuery.value = ''
    stopCode.value = ''
    stopCustom.value = null
    stopPlaceResults.value = []
    stopOpen.value = true
  } else {
    destinationQuery.value = ''
    destinationCode.value = ''
    destinationCustom.value = null
    destinationOpen.value = true
  }

}

onMounted(() => document.addEventListener('pointerdown', closeSearchOnOutside))
onBeforeUnmount(() => {
  clearTimeout(stopSearchTimer)
  clearTimeout(searchBlurTimer)
  stopSearchController?.abort()
  document.removeEventListener('pointerdown', closeSearchOnOutside)
})

function formatDuration(minutes) {
  if (!minutes) return '0 min'
  const h = Math.floor(minutes / 60)
  const m = Math.round(minutes % 60)
  return h ? `${h} h ${m} min` : `${m} min`
}

function routeUrls(mode, coords) {
  const query = `overview=full&geometries=geojson&steps=false&alternatives=true`
  if (mode === 'driving') {
    return [
      `https://router.project-osrm.org/route/v1/driving/${coords}?${query}`,
      `https://routing.openstreetmap.de/routed-car/route/v1/driving/${coords}?${query}`,
    ]
  }
  const profile = mode === 'biking' ? 'bike' : 'foot'
  return [
    `https://routing.openstreetmap.de/routed-${profile}/route/v1/driving/${coords}?${query}`,
  ]
}

async function requestRoute(url) {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), 15000)
  try {
    const response = await fetch(url, { signal: controller.signal })
    if (!response.ok) throw new Error(`Servicio de rutas: ${response.status}`)
    const data = await response.json()
    if (data.code !== 'Ok') throw new Error(data.message || 'No se encontró una ruta')
    const routes = data.routes?.filter((r) => r?.geometry?.coordinates?.length)
    if (!routes?.length) throw new Error('El servicio no devolvió la ruta')
    return routes
  } finally {
    clearTimeout(timer)
  }
}

async function calculate() {
  if (!canCalculate.value) return
  calculating.value = true
  routeError.value = ''
  routePoints.value = []
  routeOptions.value = []
  selectedRouteIndex.value = 0
  distanceKm.value = 0
  durationMinutes.value = 0

  const points = [origin.value, stop.value, destination.value].filter(Boolean)
  const coords = points.map((point) => `${point.lng},${point.lat}`).join(';')

  try {
    let routes
    let lastError
    for (const url of routeUrls(mode.value, coords)) {
      try {
        routes = await requestRoute(url)
        break
      } catch (error) {
        lastError = error
      }
    }
    if (!routes) throw lastError || new Error('No se encontró una ruta')
    routeOptions.value = routes
    selectRoute(0)
  } catch (error) {
    routeError.value = error.message || 'No se pudo calcular la ruta'
  } finally {
    calculating.value = false
  }
}

function selectRoute(index) {
  const route = routeOptions.value[index]
  if (!route) return
  selectedRouteIndex.value = index
  routePoints.value = route.geometry.coordinates.map(([lng, lat]) => [lat, lng])
  distanceKm.value = route.distance / 1000
  durationMinutes.value = route.duration / 60
}

async function exportImage() {
  if (!mapWrap.value || exporting.value) return
  exporting.value = true
  routeError.value = ''
  mapSnapshot.value = ''
  mapSnapshotMarkers.value = []
  try {
    exportTimestamp.value = new Date().toLocaleString('es-CO', { dateStyle: 'medium', timeStyle: 'short' })
    await nextTick()
    await mapRef.value?.fitRoute(true)
    await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))
    await mapRef.value?.waitForTiles()
    const snapshot = mapRef.value?.getCanvasSnapshot()
    mapSnapshot.value = snapshot?.image || ''
    mapSnapshotMarkers.value = snapshot?.markers || []
    await nextTick()
    const snapshotImage = mapWrap.value.querySelector('.map-snapshot-image')
    if (snapshotImage?.decode) await snapshotImage.decode()
    const dataUrl = await toPng(mapWrap.value, {
      cacheBust: true,
      pixelRatio: 2,
      backgroundColor: '#ffffff',
    })
    const link = document.createElement('a')
    link.download = `ruta-${origin.value?.codigo || 'origen'}-${destination.value?.codigo || 'destino'}.png`
    link.href = dataUrl
    link.click()
  } catch (error) {
    routeError.value = `No se pudo exportar la imagen: ${error?.message || 'error desconocido'}`
  } finally {
    exporting.value = false
    mapSnapshot.value = ''
    mapSnapshotMarkers.value = []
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
    </div>

    <div class="route-controls">
      <div class="field route-search-field">
        <label>Desde (origen)</label>
        <div class="input-clear">
          <input v-model="originQuery" class="inp" placeholder="Escribe código, sitio, municipio…" @focus="openSearch('origin')" @input="originOpen = true; onQueryInput('origin'); hideSearchKeyboard($event)" />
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
          <input v-model="destinationQuery" class="inp" placeholder="Escribe código, sitio, municipio…" @focus="openSearch('destination')" @input="destinationOpen = true; onQueryInput('destination'); hideSearchKeyboard($event)" />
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
      <div class="field route-search-field">
        <label>Parada intermedia (opcional)</label>
        <div class="input-clear">
          <input v-model="stopQuery" class="inp" placeholder="Sitio, código, lugar…" @focus="openSearch('stop')" @input="stopOpen = true; onQueryInput('stop'); hideSearchKeyboard($event)" />
          <button v-if="stopQuery" type="button" class="input-clear-btn" aria-label="Limpiar parada" @mousedown.prevent @click="clearQuery('stop')">×</button>
        </div>
        <div v-if="stopOpen" class="route-search-results">
          <button class="route-search-action" @mousedown.prevent @click="useLocation('stop')"><Icon name="locate" :size="15" />Mi ubicación</button>
          <button class="route-search-action" @mousedown.prevent @click="pickMap('stop')"><Icon name="map" :size="15" />Seleccionar punto en el mapa</button>
          <button v-for="s in stopResults" :key="s.codigo" class="route-search-result" @mousedown.prevent @click="selectSite('stop', s)">
            <b>{{ s.sitio }}</b><small>{{ s.codigo }} · {{ s.municipio || 'Sin municipio' }} · {{ s.departamento || 'Sin departamento' }}</small>
          </button>
          <button v-for="place in stopPlaceResults" :key="place.place_id" class="route-search-result" @mousedown.prevent @click="selectPlace(place)">
            <b>{{ place.name }}</b><small>{{ place.display_name }}</small>
          </button>
          <div v-if="stopSearching" class="route-search-empty">Buscando lugar…</div>
          <div v-if="!stopResults.length" class="route-search-empty">Sin sitios encontrados</div>
        </div>
      </div>
      <div class="field">
        <label>Medio de desplazamiento</label>
        <div class="route-modes">
          <button type="button" :class="{ on: mode === 'driving' }" aria-label="Carro" title="Carro" :aria-pressed="mode === 'driving'" @click="mode = 'driving'"><Icon name="car" :size="19" /></button>
          <button type="button" :class="{ on: mode === 'biking' }" aria-label="Bicicleta" title="Bicicleta" :aria-pressed="mode === 'biking'" @click="mode = 'biking'"><Icon name="bike" :size="19" /></button>
          <button type="button" :class="{ on: mode === 'walking' }" aria-label="A pie" title="A pie" :aria-pressed="mode === 'walking'" @click="mode = 'walking'"><Icon name="walk" :size="19" /></button>
        </div>
      </div>
      <div class="route-actions">
        <button class="btn primary route-action" :disabled="!canCalculate || calculating" @click="calculate">
          <Icon name="route" :size="16" />{{ calculating ? 'Calculando…' : 'Trazar ruta' }}
        </button>
        <button class="btn primary route-export-desktop" :disabled="!routePoints.length || exporting" @click="exportImage">
          <Icon name="down" :size="16" />{{ exporting ? 'Exportando…' : 'Exportar imagen' }}
        </button>
        <a v-if="googleMapsUrl" class="btn route-action" :href="googleMapsUrl" target="_blank" rel="noopener noreferrer">
          <Icon name="map" :size="16" />Abrir en Google Maps
        </a>
      </div>
    </div>

    <div v-if="routeError" class="route-error">{{ routeError }}</div>
    <div v-if="mapPickHint" class="route-map-hint">{{ mapPickHint === 'origin' ? 'Haz clic en el mapa para seleccionar el origen.' : mapPickHint === 'stop' ? 'Haz clic en el mapa para seleccionar la parada.' : 'Haz clic en el mapa para seleccionar el destino.' }}</div>

    <div class="route-map-section">
      <div ref="mapWrap" class="route-map-wrap" :class="{ exporting }">
        <div v-if="exporting" class="route-export-heading">
          <div><small>WOM · OPERACIÓN DE CAMPO</small><h3>Resumen del desplazamiento</h3></div>
          <span>{{ exportTimestamp }}</span>
        </div>
        <SiteMap
          ref="mapRef"
          :sites="[]"
          :snapshot="mapSnapshot"
          :snapshot-markers="mapSnapshotMarkers"
          :route="routePoints"
          :origin="origin"
          :stop="stop"
          :destination="destination"
          :mode="mode"
          fit-route
          expanded-layers
          @map-point="onMapPoint"
        >
          <div class="route-compass" aria-hidden="true"><span>N</span><i></i></div>
        </SiteMap>
        <div v-if="routePoints.length && !exporting" class="route-summary">
          <div><small>RUTA</small><b class="route-summary-mode"><Icon :name="modeIcon" :size="18" />{{ distanceKm.toFixed(1) }} km</b></div>
          <div><small>TIEMPO ESTIMADO</small><b>{{ formatDuration(durationMinutes) }}</b></div>
          <div class="route-codes" aria-label="Puntos de la ruta">
            <span class="route-code-icon origin" title="Origen" aria-label="Origen"><Icon name="locate" :size="15" /></span>
            <span v-if="stop" class="route-code-icon stop" title="Parada intermedia" aria-label="Parada intermedia"><Icon name="route" :size="15" /></span>
            <span class="route-code-icon destination" title="Destino" aria-label="Destino"><Icon name="check" :size="15" /></span>
          </div>
          <div v-if="routeOptions.length > 1" class="route-options">
            <small>ELIGE UNA RUTA</small>
            <button
              v-for="(route, index) in routeOptions"
              :key="index"
              type="button"
              :class="{ selected: selectedRouteIndex === index }"
              @click="selectRoute(index)"
            >
              <b>Ruta {{ index + 1 }}</b>
              <span>{{ (route.distance / 1000).toFixed(1) }} km · {{ formatDuration(route.duration / 60) }}</span>
            </button>
          </div>
        </div>
        <div v-if="exporting" class="route-export-footer">
          <div><small>ORIGEN</small><b>{{ origin.sitio }}</b><span>{{ origin.codigo }} · {{ Number(origin.lat).toFixed(5) }}, {{ Number(origin.lng).toFixed(5) }}</span></div>
          <div v-if="stop"><small>PARADA</small><b>{{ stop.sitio }}</b><span>{{ stop.codigo }} · {{ Number(stop.lat).toFixed(5) }}, {{ Number(stop.lng).toFixed(5) }}</span></div>
          <div><small>DESTINO</small><b>{{ destination.sitio }}</b><span>{{ destination.codigo }} · {{ Number(destination.lat).toFixed(5) }}, {{ Number(destination.lng).toFixed(5) }}</span></div>
          <div class="route-export-stats">
            <div><small>DISTANCIA RECORRIDA</small><b>{{ distanceKm.toFixed(1) }} km</b></div>
            <div><small>DURACIÓN ESTIMADA</small><b>{{ formatDuration(durationMinutes) }}</b></div>
          </div>
          <div class="route-export-brand">Mapa y ruta · {{ exportTimestamp }}</div>
        </div>
      </div>
      <button class="btn primary route-export-mobile" :disabled="!routePoints.length || exporting" @click="exportImage">
        <Icon name="down" :size="16" />{{ exporting ? 'Exportando…' : 'Exportar imagen' }}
      </button>
    </div>
  </div>
</template>
