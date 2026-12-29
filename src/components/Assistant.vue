<script setup>
import { computed, nextTick, onBeforeUnmount, ref } from 'vue'
import Icon from './Icon.vue'
import { norm } from '../store'

const props = defineProps({
  sites: { type: Array, default: () => [] },
})

const open = ref(false)
const question = ref('')
const listening = ref(false)
const messages = ref([])
const messagesEl = ref(null)
let recognition
let voiceTranscript = ''

const canSend = computed(() => question.value.trim().length > 0)

function scrollMessagesToBottom() {
  nextTick(() => {
    const element = messagesEl.value
    if (element) element.scrollTop = element.scrollHeight
  })
}

const STOP_WORDS = new Set([
  'a', 'al', 'cual', 'cual es', 'con', 'cual', 'cuál', 'de', 'del', 'dame',
  'el', 'en', 'es', 'este', 'esta', 'informacion', 'la', 'las', 'los', 'me',
  'muestra', 'muéstrame', 'para', 'por', 'que', 'qué', 'sitio', 'sitios',
  'tal', 'un', 'una', 'y',
])

const FIELD_WORDS = [
  'codigo', 'código', 'code', 'nic', 'nombre', 'sitio', 'municipio',
  'ciudad', 'departamento', 'dpto', 'direccion', 'dirección', 'ubicacion',
  'ubicación', 'tecnico', 'técnico', 'responsable', 'asignado', 'estado',
  'inspeccion', 'inspección', 'coordenadas', 'latitud', 'longitud',
  'torrero', 'tecnologia', 'tecnología', 'energia', 'energía',
  'electrificadora', 'tipo', 'prioridad', 'zona', 'region', 'región',
]

function siteTerms(query) {
  return norm(query)
    .split(/\s+/)
    .filter((term) => term.length > 2 && !STOP_WORDS.has(term) && !FIELD_WORDS.includes(term))
}

function findSite(query) {
  const needle = norm(query)
  const code = query.match(/[A-Za-z0-9]+_[A-Za-z0-9]+/i)?.[0]
  if (code) {
    const exact = props.sites.find((site) => norm(site.codigo) === norm(code))
    if (exact) return exact
  }

  const nic = query.match(/\b\d{5,10}\b/)?.[0]
  if (nic) {
    const exact = props.sites.find((site) => String(site.nic || '') === nic)
    if (exact) return exact
  }

  const terms = siteTerms(query)
  if (!terms.length) return null

  const candidates = props.sites.map((site) => {
    const text = norm([
      site.codigo, site.sitio, site.municipio, site.departamento,
      site.direccion, site.nic, site.cod_torrero, site.tecnico,
    ].join(' '))
    let score = 0
    for (const term of terms) {
      if (text.includes(term)) score += 1
    }
    const siteName = norm(site.sitio || '')
    if (siteName && needle.includes(siteName)) score += 10
    return { site, score }
  })
  candidates.sort((a, b) => b.score - a.score)
  return candidates[0]?.score > 0 ? candidates[0].site : null
}

function detectField(query) {
  const text = norm(query)
  if (text.includes('nic')) return 'nic'
  if (text.includes('codigo') || text.includes('code')) return 'codigo'
  if (text.includes('direccion')) return 'direccion'
  if (text.includes('municipio') || text.includes('ciudad')) return 'municipio'
  if (text.includes('departamento') || text.includes('dpto')) return 'departamento'
  if (text.includes('tecnico') || text.includes('responsable') || text.includes('asignado')) return 'tecnico'
  if (text.includes('estado') || text.includes('inspeccion')) return 'insp_estado'
  if (text.includes('coordenada') || text.includes('latitud') || text.includes('longitud')) return 'coordenadas'
  if (text.includes('torrero')) return 'cod_torrero'
  if (text.includes('tecnologia')) return 'tecnologia'
  if (text.includes('energia') || text.includes('electrificadora')) return 'electrificadora'
  if (text.includes('tipo')) return 'tipo_sitio'
  if (text.includes('prioridad')) return 'prioridad'
  if (text.includes('zona')) return 'zona'
  if (text.includes('region')) return 'region_huawei'
  if (text.includes('nombre') || text.includes('sitio')) return 'sitio'
  return 'resumen'
}

function valueFor(site, field) {
  if (field === 'coordenadas') {
    return site.lat != null && site.lng != null
      ? `${site.lat}, ${site.lng}`
      : 'No registrada'
  }
  const value = site[field]
  return value == null || value === '' ? 'No registrado' : String(value)
}

function answerForSite(site, query) {
  const field = detectField(query)
  const labels = {
    codigo: 'Código WOM',
    nic: 'NIC',
    sitio: 'Nombre del sitio',
    municipio: 'Municipio',
    departamento: 'Departamento',
    direccion: 'Dirección',
    tecnico: 'Técnico',
    insp_estado: 'Estado de inspección',
    coordenadas: 'Coordenadas',
    cod_torrero: 'Código torrero',
    tecnologia: 'Tecnología',
    electrificadora: 'Electrificadora',
    tipo_sitio: 'Tipo de sitio',
    prioridad: 'Prioridad',
    zona: 'Zona',
    region_huawei: 'Región Huawei',
  }
  if (field !== 'resumen') {
    return `${labels[field]} de ${site.sitio}: ${valueFor(site, field)}.`
  }
  return [
    `${site.sitio} (${site.codigo})`,
    `Municipio: ${valueFor(site, 'municipio')}`,
    `Departamento: ${valueFor(site, 'departamento')}`,
    `Dirección: ${valueFor(site, 'direccion')}`,
    `NIC: ${valueFor(site, 'nic')}`,
    `Técnico: ${valueFor(site, 'tecnico')}`,
    `Estado: ${valueFor(site, 'insp_estado')}`,
  ].join('\n')
}

function findFilter(query) {
  const needle = norm(query)
  const options = []
  for (const site of props.sites) {
    for (const [field, value] of [
      ['municipio', site.municipio],
      ['departamento', site.departamento],
      ['tecnico', site.tecnico],
      ['insp_estado', site.insp_estado],
    ]) {
      const normalized = norm(value)
      if (normalized && normalized.length > 2 && needle.includes(normalized)) {
        options.push({ field, value, length: normalized.length })
      }
    }
  }
  options.sort((a, b) => b.length - a.length)
  return options[0] || null
}

function answerForList(query) {
  const text = norm(query)
  const count = text.includes('cuantos') || text.includes('cantidad') || text.includes('numero')
  const filter = findFilter(query)
  const matches = filter
    ? props.sites.filter((site) => norm(site[filter.field]) === norm(filter.value))
    : props.sites

  if (count) {
    return filter
      ? `Hay ${matches.length} sitios con ${filter.field === 'insp_estado' ? 'estado' : filter.field} "${filter.value}".`
      : `Hay ${matches.length} sitios registrados.`
  }

  const limit = 20
  const rows = matches.slice(0, limit).map((site) =>
    `${site.codigo} · ${site.sitio} · ${site.municipio || 'Sin municipio'}`
  )
  const suffix = matches.length > limit ? `\nMostrando ${limit} de ${matches.length}.` : ''
  return `Se encontraron ${matches.length} sitios.${suffix}\n${rows.join('\n')}`
}

function answerQuestion(query) {
  const text = norm(query)
  const listQuery = text.includes('cuantos') ||
    text.includes('cantidad') ||
    text.includes('numero') ||
    text.includes('lista') ||
    text.includes('listar') ||
    text.includes('muestrame') ||
    text.includes('cuales') ||
    text.includes('todos') ||
    text.includes('todas') ||
    text.includes('que sitios') ||
    (text.includes('dame') && text.includes('sitios')) ||
    text.startsWith('sitios')

  if (listQuery) return answerForList(query)

  const site = findSite(query)
  if (!site) {
    return 'No pude identificar el sitio. Escribe el nombre exacto, el código WOM o el NIC.'
  }
  return answerForSite(site, query)
}

function speak(text) {
  if (!('speechSynthesis' in window)) {
    messages.value.push({ role: 'assistant', text: 'La lectura en voz alta no está disponible en este navegador.', error: true })
    return
  }
  window.speechSynthesis.cancel()
  const utterance = new SpeechSynthesisUtterance(text)
  utterance.lang = 'es-CO'
  window.speechSynthesis.speak(utterance)
}

function send(readAnswer = false) {
  const text = question.value.trim()
  if (!text) return
  question.value = ''
  messages.value.push({ role: 'user', text })
  const answer = answerQuestion(text)
  messages.value.push({ role: 'assistant', text: answer })
  if (readAnswer) speak(answer)
  scrollMessagesToBottom()
}

function startVoiceInput() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SpeechRecognition) {
    messages.value.push({ role: 'assistant', text: 'El dictado por voz no está disponible en este navegador. Prueba con Chrome o Edge.', error: true })
    return
  }
  if (listening.value) {
    recognition?.stop()
    return
  }
  voiceTranscript = ''
  recognition = new SpeechRecognition()
  recognition.lang = 'es-CO'
  recognition.interimResults = true
  recognition.onresult = (event) => {
    voiceTranscript = Array.from(event.results)
      .map((result) => result[0].transcript)
      .join(' ')
    question.value = voiceTranscript
  }
  recognition.onerror = (event) => {
    if (event.error !== 'aborted') {
      messages.value.push({ role: 'assistant', text: `No se pudo usar el micrófono: ${event.error}. Revisa los permisos del navegador.`, error: true })
    }
  }
  recognition.onend = () => {
    listening.value = false
    if (voiceTranscript.trim()) send(true)
  }
  try {
    recognition.start()
    listening.value = true
  } catch (error) {
    messages.value.push({ role: 'assistant', text: `No se pudo iniciar el micrófono: ${error.message}`, error: true })
  }
}

onBeforeUnmount(() => {
  if (recognition) recognition.onend = null
  recognition?.abort()
  window.speechSynthesis?.cancel()
})
</script>

<template>
  <div class="assistant">
    <section v-if="open" class="assistant-panel" aria-label="Asistente de sitios">
      <header>
        <div><b>Asistente de sitios</b><small>Consulta local de información</small></div>
        <button type="button" aria-label="Cerrar asistente" @click="open = false">×</button>
      </header>
      <div ref="messagesEl" class="assistant-messages">
        <div v-for="(message, index) in messages" :key="index" class="assistant-message-wrap" :class="`role-${message.role}`">
          <div class="assistant-message" :class="[message.role === 'assistant' ? 'bot' : 'user', { error: message.error }]">{{ message.text }}</div>
          <button v-if="message.role === 'assistant' && !message.error" type="button" class="assistant-speak" aria-label="Escuchar respuesta" title="Escuchar respuesta" @click="speak(message.text)">
            <Icon name="volume" :size="15" />
          </button>
        </div>
      </div>
      <form class="assistant-form" @submit.prevent="send()">
        <input v-model="question" maxlength="1000" placeholder="Pregúntame por código, NIC, dirección, municipio, técnico o estado…" />
        <button type="button" class="assistant-mic" :class="{ listening }" :aria-label="listening ? 'Detener dictado' : 'Hablar pregunta'" :title="listening ? 'Detener dictado' : 'Hablar pregunta'" @click="startVoiceInput"><Icon name="mic" :size="17" /></button>
        <button type="submit" :disabled="!canSend" aria-label="Enviar pregunta"><Icon name="send" :size="17" /></button>
      </form>
    </section>
    <button v-else type="button" class="assistant-fab" aria-label="Abrir asistente" title="Preguntar por sitios" @click="open = true">
      <Icon name="assistant" :size="24" />
    </button>
  </div>
</template>
