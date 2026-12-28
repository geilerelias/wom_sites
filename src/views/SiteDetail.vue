<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import SiteMap from '../components/SiteMap.vue'
import { COLUMNS } from '../columns'
import { state, INSP_CLASS, alerts } from '../store'
const route = useRoute(), router = useRouter()
const site = computed(() => state.sites.find((s) => s.codigo === route.params.codigo))
const groups = ['Identificación', 'Ubicación', 'Asignación', 'Infraestructura', 'Energía', 'Estados']
const fields = (g) => COLUMNS.filter((c) => c.group === g && c.key !== 'nota_consol')
const idx = computed(() => state.sites.indexOf(site.value))
const step = (d) => { const s = state.sites[idx.value + d]; if (s) router.push('/sitios/' + s.codigo) }
const copyStatus = ref({ key: '', state: '' })
let copyTimer

function fallbackCopy(text) {
  const textarea = document.createElement('textarea')
  textarea.value = text
  textarea.setAttribute('readonly', '')
  textarea.style.position = 'fixed'
  textarea.style.opacity = '0'
  document.body.appendChild(textarea)
  textarea.select()
  const ok = document.execCommand('copy')
  textarea.remove()
  if (!ok) throw new Error('No se pudo copiar')
}

async function copyValue(key, value) {
  const text = value == null ? '' : String(value)
  try {
    if (navigator.clipboard && window.isSecureContext) await navigator.clipboard.writeText(text)
    else fallbackCopy(text)
    copyStatus.value = { key, state: 'copied' }
  } catch {
    copyStatus.value = { key, state: 'error' }
  }
  clearTimeout(copyTimer)
  copyTimer = setTimeout(() => { copyStatus.value = { key: '', state: '' } }, 1400)
}

onBeforeUnmount(() => clearTimeout(copyTimer))
</script>
<template>
  <div v-if="!site" class="card">Sitio no encontrado. <RouterLink to="/sitios" style="color:var(--p)">Volver</RouterLink></div>
  <div v-else class="grid">
    <div class="card row sp wrap">
      <div class="row"><button class="icon-btn" @click="router.push('/sitios')"><Icon name="prev" /></button>
        <div><h2>{{ site.sitio }}</h2><p class="sub">{{ site.codigo }} · {{ site.municipio }}, {{ site.departamento }} · {{ site.tecnico }}</p></div></div>
      <div class="row"><span class="chip" :class="INSP_CLASS[site.insp_estado]">{{ site.insp_estado }}</span>
        <button class="btn sm" @click="step(-1)"><Icon name="prev" :size="14" /></button><button class="btn sm" @click="step(1)"><Icon name="next" :size="14" /></button></div>
    </div>
    <div v-if="alerts(site).length || site.nota_consol" class="card">
      <h3>Alertas de datos</h3>
      <div class="alert-box"><div v-for="a in alerts(site)" :key="a">• {{ a }}</div><div v-if="site.nota_consol">• {{ site.nota_consol }}</div></div>
    </div>
    <div v-for="g in groups" :key="g" class="card">
      <h3>{{ g }}</h3>
      <div class="fgrid"><div v-for="c in fields(g)" :key="c.key" class="field"><label>{{ c.label }}</label>
        <div
          class="detail-value copyable"
          :class="{ copied: copyStatus.key === c.key && copyStatus.state === 'copied', 'copy-error': copyStatus.key === c.key && copyStatus.state === 'error' }"
          role="button"
          tabindex="0"
          :title="copyStatus.key === c.key && copyStatus.state === 'copied' ? 'Copiado' : 'Copiar valor'"
          @click="copyValue(c.key, site[c.key])"
          @keydown.enter.prevent="copyValue(c.key, site[c.key])"
          @keydown.space.prevent="copyValue(c.key, site[c.key])"
        >
          <span>{{ site[c.key] ?? '—' }}</span>
          <small>{{ copyStatus.key === c.key ? (copyStatus.state === 'error' ? 'No se pudo copiar' : 'Copiado') : 'Copiar' }}</small>
        </div></div></div>
    </div>
    <div class="card" style="display:flex;flex-direction:column;gap:12px;height:560px">
      <div class="row sp wrap"><h3>Ubicación</h3>
        <div class="row wrap">
          <button class="btn primary sm" @click="router.push({ path: '/desplazamiento', query: { hasta: site.codigo } })"><Icon name="route" :size="14" />Generar desplazamiento hasta sitio</button>
          <a v-if="site.lat != null" class="btn sm" target="_blank" rel="noopener" :href="`https://www.openstreetmap.org/?mlat=${site.lat}&mlon=${site.lng}#map=17/${site.lat}/${site.lng}`"><Icon name="ext" :size="14" />Abrir en OpenStreetMap</a>
        </div>
      </div>
      <p class="sub" style="margin:0">Mapa de consulta. La ubicación se modifica únicamente desde Editar información.</p>
      <div class="grow" style="min-height:0"><SiteMap :sites="[site]" single /></div>
    </div>
  </div>
</template>
