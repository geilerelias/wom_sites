import { reactive, computed } from 'vue'
import { supabase } from './supabase'
import { auth } from './auth'

const LEGACY_LS = 'wom.sites.v1'
const EDIT_LS = 'wom.sites.edited.v1'
const get = (k) => { try { return localStorage.getItem(k) } catch { return null } }
const set = (k, v) => { try { localStorage.setItem(k, v); return true } catch { return false } }

export const state = reactive({
  sites: [], loaded: false, saveError: false,
  remoteError: '',
  dark: get('wom.dark') === '1',
  inspector: get('wom.inspector') || '',
})

export const INSP = ['Pendiente', 'En revisión', 'Verificado', 'Con observación']
export const INSP_CLASS = { 'Pendiente': 'mut', 'En revisión': 'warn', 'Verificado': 'ok', 'Con observación': 'err' }
export const INSP_COLOR = { 'Pendiente': '#9AA7BC', 'En revisión': '#FFAE1F', 'Verificado': '#13DEB9', 'Con observación': '#FA896B' }
export const CHECKS = [
  { key: 'chk_coord', label: 'Coordenadas' }, { key: 'chk_dir', label: 'Dirección' },
  { key: 'chk_torrero', label: 'Torrero' }, { key: 'chk_energia', label: 'Energía' },
  { key: 'chk_nic', label: 'NIC' }, { key: 'chk_acceso', label: 'Acceso' },
]
export const NUM = new Set(['lat', 'lng', 'agregador', 'bb', 'dependencias'])
export const ALERTS = ['Sin coordenadas', 'Coordenadas fuera de rango', 'Coordenadas repetidas', 'Sin dirección', 'Sin NIC', 'Sin técnico']

function persist() {
  const ok = set(EDIT_LS, JSON.stringify(state.sites))
  state.saveError = !ok
  return ok
}

export async function load() {
  try { localStorage.removeItem(LEGACY_LS) } catch { /* ignore */ }
  state.sites = await (await fetch('/sites.json')).json()
  const edited = get(EDIT_LS)
  if (edited) { try { state.sites = JSON.parse(edited) } catch { /* ignore */ } }
  state.loaded = true
}
export async function loadRemoteEdits() {
  if (!auth.authorized) return
  state.remoteError = ''
  const { data, error } = await supabase.from('sites').select('codigo,data')
  if (error) {
    state.remoteError = 'No se pudieron cargar los datos guardados en Supabase.'
    return
  }
  const remote = new Map((data || []).map((row) => [row.codigo, row.data]))
  state.sites = state.sites.map((site) => remote.has(site.codigo) ? { ...site, ...remote.get(site.codigo) } : site)
  persist()
}
export async function reset() {
  if (auth.authorized) {
    const { error } = await supabase.from('sites').delete().neq('codigo', '')
    if (error) throw new Error('No se pudieron borrar los datos remotos.')
  }
  try { localStorage.removeItem(EDIT_LS) } catch { /* ignore */ }
  state.sites = await (await fetch('/sites.json')).json()
  state.saveError = false
}
export async function saveRemoteSite(site) {
  if (!auth.authorized) throw new Error('No tienes autorización para guardar datos.')
  const { error } = await supabase.from('sites').upsert({
    codigo: site.codigo,
    data: site,
    updated_by: auth.user.id,
  }, { onConflict: 'codigo' })
  if (error) throw new Error('No se pudo guardar el sitio en Supabase.')
}
export async function saveRemoteSites(list) {
  if (!auth.authorized) throw new Error('No tienes autorización para guardar datos.')
  const rows = list.map((site) => ({
    codigo: site.codigo,
    data: site,
    updated_by: auth.user.id,
  }))
  for (let i = 0; i < rows.length; i += 100) {
    const { error } = await supabase.from('sites').upsert(rows.slice(i, i + 100), { onConflict: 'codigo' })
    if (error) throw new Error('No se pudo guardar la información en Supabase.')
  }
}
export async function replaceSites(list) {
  state.sites = list
  persist()
  await saveRemoteSites(list)
}
export function update(site, patch) { Object.assign(site, patch); return persist() }
export function today() { return new Date().toLocaleDateString('en-CA') }
export function setStatus(site, estado) {
  const p = { insp_estado: estado }
  if (estado === 'Verificado') { p.insp_por = state.inspector || site.insp_por; p.insp_fecha = today() }
  update(site, p)
}
export function setInspector(v) { state.inspector = v; set('wom.inspector', v) }
export function setDark(v) { state.dark = v; set('wom.dark', v ? '1' : '0') }

const dups = computed(() => {
  const m = new Map()
  for (const s of state.sites) if (s.lat != null && s.lng != null) {
    const k = s.lat.toFixed(5) + ',' + s.lng.toFixed(5); m.set(k, (m.get(k) || 0) + 1)
  }
  return m
})
export function alerts(s) {
  const a = []
  if (s.lat == null || s.lng == null) a.push('Sin coordenadas')
  else {
    if (s.lat < -0.5 || s.lat > 14 || s.lng < -82.5 || s.lng > -66) a.push('Coordenadas fuera de rango')
    if (dups.value.get(s.lat.toFixed(5) + ',' + s.lng.toFixed(5)) > 1) a.push('Coordenadas repetidas')
  }
  if (!s.direccion) a.push('Sin dirección')
  if (!s.nic) a.push('Sin NIC')
  if (!s.tecnico || s.tecnico === 'SIN ASIGNAR') a.push('Sin técnico')
  return a
}
export const norm = (t) => String(t ?? '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '')
export const uniq = (key) => [...new Set(state.sites.map((s) => s[key]).filter(Boolean))].sort((a, b) => a.localeCompare(b))
