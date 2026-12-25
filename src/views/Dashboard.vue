<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import { state, INSP, INSP_COLOR, INSP_CLASS, ALERTS, alerts } from '../store'
const router = useRouter()
const total = computed(() => state.sites.length)
const cnt = computed(() => Object.fromEntries(INSP.map((e) => [e, state.sites.filter((s) => s.insp_estado === e).length])))
const pct = (n) => (total.value ? Math.round((n / total.value) * 100) : 0)
const donut = computed(() => { let off = 0; return INSP.map((e) => { const p = total.value ? (cnt.value[e] / total.value) * 100 : 0; const r = { e, p, off }; off += p; return r }) })
const alertCnt = computed(() => { const m = Object.fromEntries(ALERTS.map((a) => [a, 0])); let any = 0; for (const s of state.sites) { const a = alerts(s); if (a.length) any++; a.forEach((x) => m[x]++) } return { m, any } })
function group(key, top) {
  const m = new Map()
  for (const s of state.sites) { const k = s[key] || 'Sin dato'; if (!m.has(k)) m.set(k, { k, t: 0, ...Object.fromEntries(INSP.map((e) => [e, 0])) }); const g = m.get(k); g.t++; g[s.insp_estado]++ }
  return [...m.values()].sort((a, b) => b.t - a.t).slice(0, top)
}
const tecnicos = computed(() => group('tecnico', 20))
const deptos = computed(() => group('departamento', 8))
const go = (query) => router.push({ path: '/sitios', query })
const done = computed(() => pct(cnt.value['Verificado']))
</script>
<template>
  <div class="grid">
    <div class="card hero">
      <div>
        <h2>Inspección de sitios WOM</h2>
        <p class="sub">{{ done }}% de {{ total }} sitios verificados</p>
        <div class="bar" style="margin:14px 0;width:min(360px,100%)"><i v-for="e in INSP" :key="e" :style="{ width: pct(cnt[e]) + '%', background: INSP_COLOR[e] }" /></div>
        <div class="row wrap"><button class="btn primary" @click="go({ insp: 'Pendiente' })">Ver pendientes</button><button class="btn" @click="router.push('/mapa')"><Icon name="map" :size="16" />Abrir mapa</button></div>
      </div>
      <img src="/wom-circle.png" alt="" />
    </div>
    <div class="grid g4">
      <div v-for="(m, i) in [['Pendiente', 'clock', 'b-mut'], ['En revisión', 'eye', 'b-warn'], ['Verificado', 'check', 'b-ok'], ['Con observación', 'alert', 'b-err']]" :key="m[0]" class="card kpi" @click="go({ insp: m[0] })">
        <div class="bubble" :class="m[2]"><Icon :name="m[1]" /></div>
        <div class="num">{{ cnt[m[0]] }}</div><div class="sub">{{ m[0] }} · {{ pct(cnt[m[0]]) }}%</div>
      </div>
    </div>
    <div class="grid g3">
      <div class="card">
        <h3>Estado de inspección</h3><p class="sub">Todos los sitios</p>
        <div class="row mt" style="gap:24px;flex-wrap:wrap">
          <svg class="donut" viewBox="0 0 36 36"><circle cx="18" cy="18" r="15.9155" stroke="var(--mutl)" />
            <circle v-for="d in donut" :key="d.e" cx="18" cy="18" r="15.9155" pathLength="100" :stroke="INSP_COLOR[d.e]" :stroke-dasharray="`${d.p} ${100 - d.p}`" :stroke-dashoffset="-d.off" /></svg>
          <div class="legend"><div v-for="e in INSP" :key="e"><span class="dot" :style="{ background: INSP_COLOR[e] }" /> {{ e }} <b>{{ cnt[e] }}</b></div></div>
        </div>
      </div>
      <div class="card">
        <h3>Calidad de datos</h3><p class="sub">{{ alertCnt.any }} sitios con alguna alerta</p>
        <div class="mt"><div v-for="a in ALERTS" :key="a" class="list-row" @click="go({ alerta: a })"><span class="grow">{{ a }}</span><span class="chip" :class="alertCnt.m[a] ? 'warn' : 'ok'">{{ alertCnt.m[a] }}</span></div></div>
      </div>
      <div class="card">
        <h3>Por departamento</h3><p class="sub">Avance de verificación</p>
        <div class="mt"><div v-for="d in deptos" :key="d.k" class="list-row" style="display:block" @click="go({ depto: d.k })">
          <div class="row sp"><span>{{ d.k }}</span><span class="mut">{{ d.Verificado }}/{{ d.t }}</span></div>
          <div class="bar" style="margin-top:6px"><i v-for="e in INSP" :key="e" :style="{ width: (d[e] / d.t) * 100 + '%', background: INSP_COLOR[e] }" /></div></div></div>
      </div>
    </div>
    <div class="card">
      <h3>Avance por técnico</h3><p class="sub">Toca un técnico para ver sus sitios</p>
      <div class="grid g2 mt" style="gap:0 40px">
        <div v-for="t in tecnicos" :key="t.k" class="list-row" style="display:block" @click="go({ tecnico: t.k })">
          <div class="row sp"><b>{{ t.k }}</b><span class="mut">{{ t.Verificado }}/{{ t.t }} verificados</span></div>
          <div class="bar" style="margin-top:6px"><i v-for="e in INSP" :key="e" :style="{ width: (t[e] / t.t) * 100 + '%', background: INSP_COLOR[e] }" /></div>
        </div>
      </div>
    </div>
  </div>
</template>
