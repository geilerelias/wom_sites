<script setup>
import { ref } from 'vue'
import Icon from '../components/Icon.vue'
import { COLUMNS } from '../columns'
import { state, NUM, reset, replaceSites } from '../store'
const msg = ref('')
async function exportXlsx() {
  const XLSX = await import('xlsx')
  const aoa = [COLUMNS.map((c) => c.label), ...state.sites.map((s) => COLUMNS.map((c) => s[c.key] ?? ''))]
  const ws = XLSX.utils.aoa_to_sheet(aoa)
  ws['!cols'] = COLUMNS.map((c) => ({ wch: Math.max(12, Math.min(36, c.label.length + 4)) }))
  ws['!freeze'] = { xSplit: 2, ySplit: 1 }; ws['!autofilter'] = { ref: ws['!ref'] }
  const wb = XLSX.utils.book_new(); XLSX.utils.book_append_sheet(wb, ws, 'SITIOS')
  XLSX.writeFile(wb, `WOM_SITIOS_${new Date().toLocaleDateString('en-CA')}.xlsx`)
  msg.value = `Exportados ${state.sites.length} sitios.`
}
async function importXlsx(e) {
  const file = e.target.files[0]; if (!file) return
  const XLSX = await import('xlsx')
  const wb = XLSX.read(await file.arrayBuffer())
  const ws = wb.Sheets.SITIOS || wb.Sheets[wb.SheetNames[0]]
  const data = XLSX.utils.sheet_to_json(ws, { defval: '' })
  const byLabel = Object.fromEntries(COLUMNS.map((c) => [c.label, c]))
  const map = new Map(state.sites.map((s) => [s.codigo, s]))
  let upd = 0, add = 0
  for (const r of data) {
    const row = {}
    for (const [h, v] of Object.entries(r)) { const c = byLabel[String(h).trim()]; if (c) row[c.key] = NUM.has(c.key) ? (v === '' ? null : Number(v)) : String(v).trim() }
    if (!row.codigo) continue
    const cur = map.get(row.codigo)
    if (cur) { Object.assign(cur, row); upd++ } else { const n = Object.fromEntries(COLUMNS.map((c) => [c.key, NUM.has(c.key) ? null : ''])); Object.assign(n, { insp_estado: 'Pendiente' }, row); state.sites.push(n); add++ }
  }
  try {
    await replaceSites(state.sites)
    msg.value = `Importado: ${upd} sitios actualizados y ${add} nuevos.`
  } catch (error) {
    msg.value = error.message || 'No se pudo guardar la información en Supabase.'
  }
  e.target.value = ''
}
async function restore() {
  if (confirm('Se borrarán todos los cambios e inspecciones guardados en este navegador. ¿Continuar?')) { await reset(); msg.value = 'Datos restaurados desde el Excel consolidado.' }
}
</script>
<template>
  <div class="grid g2">
    <div class="card"><div class="bubble b-ok"><Icon name="down" /></div><h3 class="mt">Exportar a Excel</h3>
      <p class="sub">Descarga los {{ state.sites.length }} sitios con ediciones, estado de inspección y observaciones.</p>
      <button class="btn primary mt" @click="exportXlsx"><Icon name="down" :size="16" />Descargar .xlsx</button></div>
    <div class="card"><div class="bubble b-info"><Icon name="up" /></div><h3 class="mt">Importar Excel</h3>
      <p class="sub">Usa el archivo exportado (columnas con los mismos nombres). Actualiza por Código WOM y agrega los sitios nuevos.</p>
      <label class="btn mt"><Icon name="up" :size="16" />Elegir archivo<input type="file" accept=".xlsx,.xls" hidden @change="importXlsx" /></label></div>
  </div>
  <div class="card mt"><h3>Datos guardados</h3>
    <p class="sub">Los cambios autorizados se guardan en Supabase. Exporta el Excel con frecuencia como respaldo.</p>
    <button class="btn mt" @click="restore"><Icon name="alert" :size="16" />Restaurar datos originales</button>
    <p v-if="msg" class="alert-box" style="background:var(--okl);color:var(--okt)">{{ msg }}</p></div>
</template>
