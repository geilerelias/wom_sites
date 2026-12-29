<script setup>
import 'maplibre-gl/dist/maplibre-gl.css'
import mapWorkerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'
import { onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { INSP_COLOR } from '../store'

const props = defineProps({
  sites: { type: Array, default: () => [] },
  single: Boolean,
  route: { type: Array, default: () => [] },
  origin: { type: Object, default: null },
  stop: { type: Object, default: null },
  destination: { type: Object, default: null },
  mode: { type: String, default: 'driving' },
  fitRoute: Boolean,
  expandedLayers: Boolean,
  editable: Boolean,
  snapshot: { type: String, default: '' },
  snapshotMarkers: { type: Array, default: () => [] },
})
const emit = defineEmits(['pick', 'move', 'mapPoint'])
const el = ref(null)
const styleName = ref('liberty')
const mapError = ref('')
const styles = [
  { id: 'liberty', label: 'Liberty' },
  { id: 'positron', label: 'Claro' },
  { id: 'bright', label: 'Bright' },
]
const home = [-74.4, 10.6]
let map
let MapLibreMap
let LngLatBounds
let Marker
let NavigationControl
let Popup
let siteMarker
let sitePopup
let routeMarkers = []
let firstFit = true
let siteClickBound = false
let styleReady = false

const routeMarkerSymbols = {
  driving: '<path d="M5 17h14l1-5-2-5H6l-2 5 1 5z"/><path d="M4 12h16M7 17v2m10-2v2"/><circle cx="7.5" cy="14.5" r=".8"/><circle cx="16.5" cy="14.5" r=".8"/>',
  biking: '<circle cx="5.5" cy="17.5" r="3.5"/><circle cx="18.5" cy="17.5" r="3.5"/><path d="m12 6 3 5h-5l-4.5 6.5M9 8h4m-1 0 4 9.5m-6-6h5"/>',
  walking: '<circle cx="13" cy="4.5" r="2"/><path d="m11 10 3-2 3 3 3 1M11 10l-2 5 4 2 1 5m-5-7-4 5m6-10 2 4-2 4"/>',
  stop: '<path d="M12 5l7 7-7 7-7-7 7-7z"/>',
  destination: '<circle cx="12" cy="12" r="3"/>',
}

function styleUrl(name) {
  return `https://tiles.openfreemap.org/styles/${name}`
}

function coordinates(site) {
  if (site?.lat == null || site?.lng == null || site.lat === '' || site.lng === '') return null
  const lng = Number(site?.lng)
  const lat = Number(site?.lat)
  return Number.isFinite(lng) && Number.isFinite(lat) ? [lng, lat] : null
}

function emptyFeatureCollection() {
  return { type: 'FeatureCollection', features: [] }
}

function ensureDataLayers() {
  if (!map || !styleReady) return
  if (!map.getSource('sites')) {
    map.addSource('sites', { type: 'geojson', data: emptyFeatureCollection() })
    map.addLayer({
      id: 'site-points',
      type: 'circle',
      source: 'sites',
      paint: {
        'circle-radius': 6,
        'circle-color': ['get', 'color'],
        'circle-stroke-color': '#ffffff',
        'circle-stroke-width': 1.5,
      },
    })
  }
  if (!map.getSource('route')) {
    map.addSource('route', {
      type: 'geojson',
      data: { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: [] } },
    })
    map.addLayer({
      id: 'route-casing',
      type: 'line',
      source: 'route',
      layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: { 'line-color': '#ffffff', 'line-width': 12, 'line-opacity': 0.95 },
    })
    map.addLayer({
      id: 'route-line',
      type: 'line',
      source: 'route',
      layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: { 'line-color': '#5A2483', 'line-width': 7, 'line-opacity': 0.92 },
    })
  }
  if (!siteClickBound) {
    map.on('click', 'site-points', (event) => {
      const index = Number(event.features?.[0]?.properties?.index)
      const site = props.sites[index]
      if (site) emit('pick', site)
    })
    map.on('mouseenter', 'site-points', (event) => {
      map.getCanvas().style.cursor = 'pointer'
      const feature = event.features?.[0]
      if (feature) sitePopup.setLngLat(event.lngLat).setText(String(feature.properties?.name || '')).addTo(map)
    })
    map.on('mousemove', 'site-points', (event) => sitePopup.setLngLat(event.lngLat))
    map.on('mouseleave', 'site-points', () => {
      map.getCanvas().style.cursor = ''
      sitePopup.remove()
    })
    siteClickBound = true
  }
}

function drawSites() {
  if (!map || !styleReady) return
  ensureDataLayers()
  if (props.single) {
    const site = props.sites[0]
    const point = coordinates(site)
    if (!point) {
      siteMarker?.remove()
      siteMarker = null
      map.setCenter(home)
      map.setZoom(7)
      return
    }
    if (!siteMarker) {
      const element = document.createElement('div')
      element.className = 'map-marker-shell'
      const pin = document.createElement('div')
      pin.className = 'pin'
      element.append(pin)
      siteMarker = new Marker({ element, anchor: 'bottom', draggable: props.editable })
        .setLngLat(point)
        .addTo(map)
      if (props.editable) {
        siteMarker.on('dragend', () => {
          const position = siteMarker.getLngLat()
          emit('move', { lat: +position.lat.toFixed(6), lng: +position.lng.toFixed(6) })
        })
      }
      map.setCenter(point)
      map.setZoom(16)
    } else {
      siteMarker.setLngLat(point)
      if (!map.getBounds().contains(point)) map.panTo(point)
    }
    return
  }

  const source = map.getSource('sites')
  if (!source) return
  source.setData({
    type: 'FeatureCollection',
    features: props.sites.flatMap((site, index) => {
      const point = coordinates(site)
      if (!point) return []
      return [{
        type: 'Feature',
        properties: {
          index,
          name: site.sitio || '',
          color: INSP_COLOR[site.insp_estado] || '#9AA7BC',
        },
        geometry: { type: 'Point', coordinates: point },
      }]
    }),
  })

  const points = props.sites.map(coordinates).filter(Boolean)
  if (points.length && (firstFit || points.length < 400)) {
    const bounds = new LngLatBounds(points[0], points[0])
    points.slice(1).forEach((point) => bounds.extend(point))
    map.fitBounds(bounds, {
      padding: 30,
      maxZoom: 14,
      duration: 0,
    })
    firstFit = false
  }
  drawRoute()
}

function clearRouteMarkers() {
  routeMarkers.forEach((marker) => marker.remove())
  routeMarkers = []
}

function addRouteMarker(site, kind, color) {
  const point = coordinates(site)
  if (!point) return
  const element = document.createElement('div')
  element.className = 'map-marker-shell'
  const markerLabels = {
    driving: 'Origen en carro',
    biking: 'Origen en bicicleta',
    walking: 'Origen a pie',
    stop: 'Parada',
    destination: 'Destino',
  }
  element.setAttribute('aria-label', kind === 'origin' ? markerLabels[props.mode] || markerLabels.driving : markerLabels[kind])
  const pin = document.createElement('div')
  pin.className = 'route-pin'
  pin.style.setProperty('--pin', color)
  const symbol = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  symbol.setAttribute('viewBox', '0 0 24 24')
  symbol.setAttribute('class', `route-pin-symbol ${kind}`)
  symbol.setAttribute('aria-hidden', 'true')
  symbol.innerHTML = routeMarkerSymbols[kind === 'origin' ? props.mode : kind] || routeMarkerSymbols.driving
  pin.append(symbol)
  element.append(pin)
  routeMarkers.push(new Marker({ element, anchor: 'bottom' }).setLngLat(point).addTo(map))
}

function drawRoute() {
  if (!map || !styleReady) return
  ensureDataLayers()
  const source = map.getSource('route')
  if (!source) return
  const points = props.route.map(([lat, lng]) => [Number(lng), Number(lat)])
  source.setData(points.length > 1
    ? { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: points } }
    : emptyFeatureCollection())
  clearRouteMarkers()
  if (!props.route.length) return
  addRouteMarker(props.origin, 'origin', '#13DEB9')
  addRouteMarker(props.stop, 'stop', '#FFAE1F')
  addRouteMarker(props.destination, 'destination', '#E53935')
  if (props.fitRoute) fitRoute()
}

function fitRoute(forExport = false) {
  if (!map || !props.route.length) return
  const points = props.route.map(([lat, lng]) => [Number(lng), Number(lat)])
  const bounds = new LngLatBounds(points[0], points[0])
  points.slice(1).forEach((point) => bounds.extend(point))
  if (!bounds.isEmpty()) {
    map.resize()
    const { width, height } = map.getContainer().getBoundingClientRect()
    const horizontalPadding = Math.min(96, Math.round(width * 0.12))
    const verticalPadding = Math.min(72, Math.round(height * 0.12))
    map.fitBounds(bounds, {
      padding: {
        top: forExport ? verticalPadding : Math.max(160, verticalPadding),
        right: horizontalPadding,
        bottom: verticalPadding,
        left: horizontalPadding,
      },
      maxZoom: forExport ? 13 : 14,
      duration: 0,
    })
  }
}

async function waitForTiles() {
  if (!map) throw new Error(mapError.value || 'El mapa todavía se está iniciando.')
  const deadline = Date.now() + 20000
  while (Date.now() < deadline) {
    if (map.isStyleLoaded() && map.areTilesLoaded()) {
      await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))
      return
    }
    await new Promise((resolve) => setTimeout(resolve, 100))
  }
  throw new Error('El mapa vectorial no terminó de cargar. Revisa la conexión y vuelve a exportar.')
}

function selectStyle(name) {
  if (!map || !styles.some((style) => style.id === name) || styleName.value === name) return
  styleName.value = name
  mapError.value = ''
  styleReady = false
  map.setStyle(styleUrl(name))
}

onMounted(async () => {
  try {
    const maplibre = await import('maplibre-gl')
    maplibre.config.WORKER_URL = mapWorkerUrl
    MapLibreMap = maplibre.Map
    LngLatBounds = maplibre.LngLatBounds
    Marker = maplibre.Marker
    NavigationControl = maplibre.NavigationControl
    Popup = maplibre.Popup
    map = new MapLibreMap({
      container: el.value,
      style: styleUrl(styleName.value),
      center: home,
      zoom: 7,
      maxPitch: 60,
      preserveDrawingBuffer: true,
      attributionControl: true,
    })
    map.addControl(new NavigationControl(), 'bottom-right')
    sitePopup = new Popup({ closeButton: false, closeOnClick: false, offset: 10 })
    map.on('style.load', () => {
      styleReady = true
      mapError.value = ''
      ensureDataLayers()
      drawSites()
    })
    map.on('click', (event) => {
      const point = { lat: +event.lngLat.lat.toFixed(6), lng: +event.lngLat.lng.toFixed(6) }
      if (props.single && props.editable) emit('move', point)
      else emit('mapPoint', point)
    })
    map.on('error', (event) => {
      if (!map.isStyleLoaded()) {
        mapError.value = event.error?.message || 'No se pudo cargar el estilo del mapa.'
      }
    })
    setTimeout(() => map?.resize(), 250)
  } catch (error) {
    mapError.value = `No se pudo iniciar el mapa: ${error.message}`
  }
})

watch(() => props.sites, drawSites)
watch(() => props.single && props.sites[0] && [props.sites[0].lat, props.sites[0].lng], drawSites)
watch(() => [props.route, props.origin, props.stop, props.destination, props.mode], drawRoute)
onBeforeUnmount(() => {
  siteMarker?.remove()
  clearRouteMarkers()
  sitePopup?.remove()
  map?.remove()
})

defineExpose({
  getElement: () => el.value,
  getCanvasSnapshot: () => {
    if (!map) throw new Error(mapError.value || 'El mapa todavía se está iniciando.')
    const markers = [
      { site: props.origin, kind: 'origin', color: '#13DEB9', mode: props.mode },
      { site: props.stop, kind: 'stop', color: '#FFAE1F', mode: props.mode },
      { site: props.destination, kind: 'destination', color: '#E53935', mode: props.mode },
    ].flatMap(({ site, kind, color, mode }) => {
      const point = coordinates(site)
      if (!point) return []
      const projected = map.project(point)
      return [{ kind, color, mode, x: projected.x, y: projected.y }]
    })
    return { image: map.getCanvas().toDataURL('image/png'), markers }
  },
  fitRoute,
  waitForTiles,
})
</script>

<template>
  <div ref="el" class="map maplibre-map" :class="{ 'has-snapshot': snapshot }">
    <img v-if="snapshot" class="map-snapshot-image" :src="snapshot" alt="" aria-hidden="true" />
    <div v-if="snapshot" class="map-snapshot-markers" aria-hidden="true">
      <div
        v-for="marker in snapshotMarkers"
        :key="marker.kind"
        class="map-marker-shell map-snapshot-marker"
        :style="{ left: `${marker.x}px`, top: `${marker.y}px` }"
      >
        <div class="route-pin" :style="{ '--pin': marker.color }">
          <svg
            viewBox="0 0 24 24"
            :class="['route-pin-symbol', marker.kind]"
            aria-hidden="true"
            v-html="routeMarkerSymbols[marker.kind === 'origin' ? marker.mode : marker.kind] || routeMarkerSymbols.driving"
          />
        </div>
      </div>
    </div>
    <div class="map-style-control" role="group" aria-label="Estilo del mapa">
      <button
        v-for="style in styles"
        :key="style.id"
        type="button"
        :class="{ active: styleName === style.id }"
        :aria-pressed="styleName === style.id"
        @click="selectStyle(style.id)"
      >{{ style.label }}</button>
    </div>
    <div v-if="mapError" class="map-error" role="status">{{ mapError }}</div>
    <slot />
  </div>
</template>
