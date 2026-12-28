<script setup>
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { INSP_COLOR } from '../store'
const props = defineProps({
  sites: { type: Array, default: () => [] },
  single: Boolean,
  route: { type: Array, default: () => [] },
  origin: { type: Object, default: null },
  stop: { type: Object, default: null },
  destination: { type: Object, default: null },
  fitRoute: Boolean,
  expandedLayers: Boolean,
  editable: Boolean,
})
const emit = defineEmits(['pick', 'move', 'mapPoint'])
const el = ref(null)
let map, group, routeGroup, marker, tileLayer, activeBaseLayer, firstFit = true
const home = [10.6, -74.4]

function routeIcon(label, color) {
  return L.divIcon({
    className: '',
    html: `<div class="route-pin" style="--pin:${color}"><span>${label}</span></div>`,
    iconSize: [32, 32],
    iconAnchor: [16, 32],
  })
}

function drawRoute() {
  if (!map) return
  routeGroup?.remove()
  routeGroup = L.layerGroup().addTo(map)
  if (!props.route.length) return

  const line = L.polyline(props.route, {
    color: '#5A2483',
    weight: 7,
    opacity: 0.9,
    lineCap: 'round',
    lineJoin: 'round',
  }).addTo(routeGroup)

  if (props.origin?.lat != null && props.origin?.lng != null) {
    L.marker([props.origin.lat, props.origin.lng], { icon: routeIcon('A', '#13DEB9') }).addTo(routeGroup)
  }
  if (props.stop?.lat != null && props.stop?.lng != null) {
    L.marker([props.stop.lat, props.stop.lng], { icon: routeIcon('P', '#FFAE1F') }).addTo(routeGroup)
  }
  if (props.destination?.lat != null && props.destination?.lng != null) {
    L.marker([props.destination.lat, props.destination.lng], { icon: routeIcon('B', '#FA896B') }).addTo(routeGroup)
  }
  if (props.fitRoute) map.fitBounds(line.getBounds(), { padding: [48, 48], maxZoom: 14 })
}

function fitRoute() {
  if (!map || !props.route.length) return
  const bounds = L.latLngBounds(props.route)
  if (!bounds.isValid()) return
  map.invalidateSize()
  map.fitBounds(bounds, { padding: [48, 48], maxZoom: 14 })
}

function waitForTiles() {
  if (!activeBaseLayer) return Promise.resolve()
  return new Promise((resolve) => {
    let timer
    const done = () => {
      clearTimeout(timer)
      activeBaseLayer.off('load', done)
      resolve()
    }
    timer = setTimeout(done, 1200)
    if (typeof activeBaseLayer.redraw === 'function') {
      activeBaseLayer.once('load', done)
      activeBaseLayer.redraw()
    }
  })
}

function draw() {
  if (!map) return
  if (props.single) {
    const s = props.sites[0]
    if (!s) return
    if (s.lat == null) { map.setView(home, 7); marker?.remove(); marker = null; return }
    const ll = [s.lat, s.lng]
    if (!marker) {
      marker = L.marker(ll, { draggable: props.editable, icon: L.divIcon({ className: '', html: '<div class="pin"></div>', iconSize: [22, 22], iconAnchor: [11, 22] }) }).addTo(map)
      if (props.editable) marker.on('dragend', () => { const p = marker.getLatLng(); emit('move', { lat: +p.lat.toFixed(6), lng: +p.lng.toFixed(6) }) })
      map.setView(ll, 16)
    } else { marker.setLatLng(ll); if (!map.getBounds().contains(ll)) map.panTo(ll) }
    return
  }
  group?.remove()
  group = L.layerGroup().addTo(map)
  const renderer = L.canvas({ padding: 0.5 })
  const pts = []
  for (const s of props.sites) {
    if (s.lat == null || s.lng == null) continue
    pts.push([s.lat, s.lng])
    L.circleMarker([s.lat, s.lng], { renderer, radius: 6, weight: 1.5, color: '#fff', fillColor: INSP_COLOR[s.insp_estado] || '#9AA7BC', fillOpacity: 0.95 })
      .bindTooltip(s.sitio).on('click', () => emit('pick', s)).addTo(group)
  }
  if (pts.length && (firstFit || pts.length < 400)) { map.fitBounds(pts, { padding: [30, 30], maxZoom: 14 }); firstFit = false }
  drawRoute()
}

onMounted(() => {
  map = L.map(el.value, { preferCanvas: true }).setView(home, 7)
  tileLayer = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, crossOrigin: 'anonymous', attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' }).addTo(map)
  const hot = L.tileLayer('https://{s}.tile.openstreetmap.fr/hot/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '© OpenStreetMap, Humanitarian OSM' })
  const topo = L.tileLayer('https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png', { maxZoom: 17, attribution: '© OpenStreetMap, SRTM | © OpenTopoMap' })
  const satellite = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
    maxZoom: 19,
    crossOrigin: 'anonymous',
    attribution: 'Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics',
  })
  const satelliteHybridImagery = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
    maxZoom: 19,
    crossOrigin: 'anonymous',
    attribution: 'Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics',
  })
  const satelliteLabels = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}', {
    maxZoom: 19,
    crossOrigin: 'anonymous',
    attribution: 'Labels © Esri',
  })
  const satelliteHybrid = L.layerGroup([satelliteHybridImagery, satelliteLabels])
  activeBaseLayer = tileLayer
  map.on('baselayerchange', (e) => { activeBaseLayer = e.layer })
  L.control.layers({
    'OpenStreetMap': tileLayer,
    'OSM Humanitario': hot,
    'Topográfico': topo,
    'Satélite': satellite,
    'Satélite + nombres': satelliteHybrid,
  }, null, { collapsed: !props.expandedLayers }).addTo(map)
  map.on('click', (e) => {
    const point = { lat: +e.latlng.lat.toFixed(6), lng: +e.latlng.lng.toFixed(6) }
    if (props.single && props.editable) emit('move', point)
    else emit('mapPoint', point)
  })
  draw()
  setTimeout(() => map.invalidateSize(), 250)
})
watch(() => props.sites, draw)
watch(() => props.single && props.sites[0] && [props.sites[0].lat, props.sites[0].lng], draw)
watch(() => [props.route, props.origin, props.stop, props.destination], drawRoute)
onBeforeUnmount(() => map?.remove())

defineExpose({
  getElement: () => el.value,
  fitRoute,
  waitForTiles,
})
</script>
<template><div ref="el" class="map"></div></template>
