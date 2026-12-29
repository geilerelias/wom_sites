<script setup>
import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import { state, INSP, INSP_CLASS, ALERTS, alerts, uniq, norm } from '../store'
const route = useRoute(), router = useRouter()
const keys = ['q', 'depto', 'zona', 'tecnico', 'insp', 'alerta', 'fm']
const f = reactive(Object.fromEntries(keys.map((k) => [k, route.query[k] || ''])))
watch(() => route.query, (q) => keys.forEach((k) => (f[k] = q[k] || '')))
const page = ref(1), size = 25
const expandedCodes = ref([])
let searchBlurTimer
watch(f, () => (page.value = 1))
const deptos = computed(() => uniq('departamento')), zonas = computed(() => uniq('zona')), tecnicos = computed(() => uniq('tecnico')), fms = computed(() => uniq('estado_fm'))
const rows = computed(() => {
  const q = norm(f.q)
  return state.sites.filter((s) => {
    if (f.depto && s.departamento !== f.depto) return false
    if (f.zona && s.zona !== f.zona) return false
    if (f.tecnico && s.tecnico !== f.tecnico) return false
    if (f.insp && s.insp_estado !== f.insp) return false
    if (f.fm && s.estado_fm !== f.fm) return false
    if (f.alerta) { const a = alerts(s); if (f.alerta === 'any' ? !a.length : !a.includes(f.alerta)) return false }
    if (q && !norm([s.codigo, s.sitio, s.municipio, s.direccion, s.nic, s.cod_torrero].join(' ')).includes(q)) return false
    return true
  })
})
const pages = computed(() => Math.max(1, Math.ceil(rows.value.length / size)))
const view = computed(() => rows.value.slice((page.value - 1) * size, page.value * size))
const clear = () => { keys.forEach((k) => (f[k] = '')); router.replace({ query: {} }) }
const toggleExpanded = (codigo) => {
  const index = expandedCodes.value.indexOf(codigo)
  if (index >= 0) expandedCodes.value.splice(index, 1)
  else expandedCodes.value.push(codigo)
}
function hideSearchKeyboard(event) {
  if (!window.matchMedia('(pointer: coarse)').matches) return
  clearTimeout(searchBlurTimer)
  const input = event.target
  searchBlurTimer = setTimeout(() => {
    if (document.activeElement === input) input.blur()
  }, 1200)
}
onBeforeUnmount(() => clearTimeout(searchBlurTimer))
</script>
<template>
  <div class="card">
    <div class="row sp wrap"><div><h3>Sitios</h3><p class="sub">{{ rows.length }} de {{ state.sites.length }}</p></div><button class="btn sm" @click="clear">Limpiar filtros</button></div>
    <div class="filters" style="margin-top:16px">
      <div class="input-clear">
        <input v-model="f.q" class="inp" placeholder="Buscar código, sitio, NIC, dirección…" @input="hideSearchKeyboard($event)" />
        <button v-if="f.q" type="button" class="input-clear-btn" aria-label="Limpiar búsqueda" @click="f.q = ''">×</button>
      </div>
      <select v-model="f.depto" class="inp"><option value="">Departamento</option><option v-for="d in deptos" :key="d">{{ d }}</option></select>
      <select v-model="f.zona" class="inp"><option value="">Zona</option><option v-for="z in zonas" :key="z">{{ z }}</option></select>
      <select v-model="f.tecnico" class="inp"><option value="">Técnico</option><option v-for="d in tecnicos" :key="d">{{ d }}</option></select>
      <select v-model="f.insp" class="inp"><option value="">Inspección</option><option v-for="d in INSP" :key="d">{{ d }}</option></select>
      <select v-model="f.fm" class="inp"><option value="">Estado FM</option><option v-for="d in fms" :key="d">{{ d }}</option></select>
      <select v-model="f.alerta" class="inp"><option value="">Alertas</option><option value="any">Con alguna alerta</option><option v-for="d in ALERTS" :key="d">{{ d }}</option></select>
    </div>
    <div class="tbl-wrap">
      <table>
        <thead><tr><th>Código</th><th>Sitio</th><th>Municipio</th><th>Técnico</th><th>Estado FM</th><th>Inspección</th><th>Alertas</th></tr></thead>
        <tbody>
          <template v-for="s in view" :key="s.codigo">
            <tr class="hov" @click="router.push('/sitios/' + s.codigo)">
              <td class="mobile-summary-cell mobile-expand-cell">
                <button type="button" class="mobile-expand-btn" :aria-expanded="expandedCodes.includes(s.codigo)" :aria-label="expandedCodes.includes(s.codigo) ? 'Contraer datos' : 'Expandir datos'" @click.stop="toggleExpanded(s.codigo)">
                  {{ expandedCodes.includes(s.codigo) ? '−' : '+' }}
                </button>
              </td>
              <td class="mobile-summary-cell mobile-name"><b>{{ s.sitio }}</b></td>
              <td class="mobile-summary-cell mobile-code">{{ s.codigo }}</td>
              <td data-label="Código">{{ s.codigo }}</td>
              <td data-label="Sitio"><b>{{ s.sitio }}</b><div class="sub">{{ s.departamento }}</div></td>
              <td data-label="Municipio">{{ s.municipio }}</td>
              <td data-label="Técnico">{{ s.tecnico }}</td>
              <td data-label="Estado FM">{{ s.estado_fm }}</td>
              <td data-label="Inspección"><span class="chip" :class="INSP_CLASS[s.insp_estado]">{{ s.insp_estado }}</span></td>
              <td data-label="Alertas"><span v-if="alerts(s).length" class="chip warn" :title="alerts(s).join(', ')">{{ alerts(s).length }}</span></td>
            </tr>
            <tr v-if="expandedCodes.includes(s.codigo)" class="mobile-details">
              <td colspan="7">
                <div class="mobile-detail-grid">
                  <div class="mobile-detail" data-label="Departamento"><b>{{ s.departamento || 'Sin dato' }}</b></div>
                  <div class="mobile-detail" data-label="Municipio"><b>{{ s.municipio || 'Sin dato' }}</b></div>
                  <div class="mobile-detail" data-label="Técnico"><b>{{ s.tecnico || 'Sin dato' }}</b></div>
                  <div class="mobile-detail" data-label="Estado FM"><b>{{ s.estado_fm || 'Sin dato' }}</b></div>
                  <div class="mobile-detail" data-label="Inspección"><span class="chip" :class="INSP_CLASS[s.insp_estado]">{{ s.insp_estado }}</span></div>
                  <div class="mobile-detail" data-label="Alertas"><b>{{ alerts(s).length ? alerts(s).join(', ') : 'Sin alertas' }}</b></div>
                </div>
              </td>
            </tr>
          </template>
          <tr v-if="!view.length"><td colspan="7" class="mut" style="text-align:center;padding:30px">Sin resultados</td></tr>
        </tbody>
      </table>
    </div>
    <div class="pager"><span class="mut">Página {{ page }} de {{ pages }}</span>
      <button class="btn sm" :disabled="page <= 1" @click="page--"><Icon name="prev" :size="14" /></button><button class="btn sm" :disabled="page >= pages" @click="page++"><Icon name="next" :size="14" /></button></div>
  </div>
</template>
