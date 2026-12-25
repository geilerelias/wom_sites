<script setup>
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import SiteMap from '../components/SiteMap.vue'
import { state, INSP, INSP_CLASS, INSP_COLOR, uniq } from '../store'
const router = useRouter()
const f = reactive({ depto: '', tecnico: '', insp: '' })
const picked = ref(null)
const list = computed(() => state.sites.filter((s) => (!f.depto || s.departamento === f.depto) && (!f.tecnico || s.tecnico === f.tecnico) && (!f.insp || s.insp_estado === f.insp)))
</script>
<template>
  <div class="card" style="display:flex;flex-direction:column;gap:14px;height:calc(100vh - 150px);min-height:520px">
    <div class="row wrap">
      <h3>Mapa de sitios</h3><span class="sub">{{ list.length }} sitios</span>
      <select v-model="f.depto" class="inp" style="width:180px"><option value="">Departamento</option><option v-for="d in uniq('departamento')" :key="d">{{ d }}</option></select>
      <select v-model="f.tecnico" class="inp" style="width:180px"><option value="">Técnico</option><option v-for="d in uniq('tecnico')" :key="d">{{ d }}</option></select>
      <select v-model="f.insp" class="inp" style="width:180px"><option value="">Inspección</option><option v-for="d in INSP" :key="d">{{ d }}</option></select>
      <div class="row right wrap"><span v-for="e in INSP" :key="e" class="row" style="gap:6px"><span class="dot" :style="{ background: INSP_COLOR[e] }" />{{ e }}</span></div>
    </div>
    <div class="grow" style="position:relative;min-height:0">
      <SiteMap :sites="list" @pick="picked = $event" />
      <div v-if="picked" class="card" style="position:absolute;left:14px;bottom:14px;z-index:500;padding:16px;width:min(320px,80%)">
        <div class="row sp"><b>{{ picked.sitio }}</b><span class="chip" :class="INSP_CLASS[picked.insp_estado]">{{ picked.insp_estado }}</span></div>
        <p class="sub">{{ picked.codigo }} · {{ picked.municipio }} · {{ picked.tecnico }}</p>
        <button class="btn primary sm" @click="router.push('/sitios/' + picked.codigo)">Abrir ficha</button>
      </div>
    </div>
  </div>
</template>
