<script setup>
import { computed, ref } from 'vue'
import Icon from '../components/Icon.vue'
import { COLUMNS } from '../columns'
import { state, NUM, norm, reset, update, saveRemoteSite } from '../store'

const q = ref('')
const selected = ref(null)
const draft = ref(null)
const msg = ref('')
const saving = ref(false)
const groups = ['Identificación', 'Ubicación', 'Asignación', 'Infraestructura', 'Energía', 'Estados', 'Inspección']
const results = computed(() => {
  const needle = norm(q.value)
  if (!needle) return []
  return state.sites.filter((s) => norm([
    s.codigo, s.sitio, s.municipio, s.departamento, s.direccion, s.nic, s.tecnico,
  ].join(' ')).includes(needle)).slice(0, 12)
})
const fields = (group) => COLUMNS.filter((c) => c.group === group)

function selectSite(site) {
  selected.value = site
  draft.value = { ...site }
  q.value = `${site.codigo} · ${site.sitio}`
  msg.value = ''
}

function onField(key, value) {
  if (NUM.has(key)) draft.value[key] = value === '' ? null : Number(value)
  else draft.value[key] = value
}

async function save() {
  if (!selected.value || !draft.value) return
  saving.value = true
  try {
    const saved = update(selected.value, draft.value)
    if (!saved) throw new Error('No se pudo guardar localmente.')
    await saveRemoteSite(selected.value)
    msg.value = `Información de ${selected.value.codigo} guardada.`
  } catch (error) {
    msg.value = error.message || 'No se pudo guardar la información.'
  } finally {
    saving.value = false
  }
}

async function restore() {
  if (!confirm('Se eliminarán las modificaciones realizadas desde Editar información y se volverá a la fuente original.')) return
  await reset()
  selected.value = null
  draft.value = null
  q.value = ''
  msg.value = 'Fuente original restaurada.'
}

function downloadSource() {
  const blob = new Blob([JSON.stringify(state.sites, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `wom-sitios-${new Date().toLocaleDateString('en-CA')}.json`
  link.click()
  URL.revokeObjectURL(url)
  msg.value = 'Fuente JSON descargada.'
}
</script>

<template>
  <div class="grid">
    <div class="card">
      <div class="row sp wrap">
        <div><h2>Editar información de sitios</h2><p class="sub">Esta opción modifica la fuente de datos. Las fichas normales siguen siendo solo de consulta.</p></div>
        <div class="row wrap">
          <button class="btn sm" @click="downloadSource"><Icon name="down" :size="15" />Descargar fuente JSON</button>
          <button class="btn sm" @click="restore"><Icon name="alert" :size="15" />Restaurar fuente original</button>
        </div>
      </div>
      <div class="edit-search">
        <div class="input-clear">
          <input v-model="q" class="inp" placeholder="Buscar sitio para editar…" />
          <button v-if="q" type="button" class="input-clear-btn" aria-label="Limpiar búsqueda" @click="q = ''; selected = null; draft = null">×</button>
        </div>
        <div v-if="q && results.length" class="edit-results">
          <button v-for="s in results" :key="s.codigo" @click="selectSite(s)">
            <b>{{ s.sitio }}</b><small>{{ s.codigo }} · {{ s.municipio || 'Sin municipio' }} · {{ s.departamento || 'Sin departamento' }}</small>
          </button>
        </div>
        <div v-if="q && !results.length" class="edit-empty">Sin sitios encontrados</div>
      </div>
      <p v-if="msg" class="alert-box" style="background:var(--okl);color:var(--okt)">{{ msg }}</p>
    </div>

    <div v-if="draft" class="card">
      <div class="row sp wrap">
        <div><h3>{{ draft.sitio }}</h3><p class="sub">{{ draft.codigo }}</p></div>
        <button class="btn primary" :disabled="saving" @click="save"><Icon name="check" :size="15" />{{ saving ? 'Guardando…' : 'Guardar cambios' }}</button>
      </div>
      <div v-for="g in groups" :key="g" class="edit-group">
        <h3>{{ g }}</h3>
        <div class="fgrid">
          <div v-for="c in fields(g)" :key="c.key" class="field">
            <label>{{ c.label }}</label>
            <input
              class="inp"
              :type="NUM.has(c.key) ? 'number' : 'text'"
              :step="c.key === 'lat' || c.key === 'lng' ? 'any' : 1"
              :readonly="c.key === 'codigo'"
              :value="draft[c.key] ?? ''"
              @input="onField(c.key, $event.target.value)"
            />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
