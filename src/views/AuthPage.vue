<script setup>
import { computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { auth, signInWithGoogle, signOut } from '../auth'

const route = useRoute()
const router = useRouter()
const unauthorized = computed(() =>
  route.query.unauthorized === '1' || (!auth.loading && auth.user && !auth.authorized)
)

watch(
  () => [auth.loading, auth.user, auth.authorized],
  () => {
    if (!auth.loading && auth.user && auth.authorized) {
      router.replace(typeof route.query.redirect === 'string' ? route.query.redirect : '/')
    }
  },
)
</script>

<template>
  <div class="auth-page">
    <div class="card auth-card">
      <img src="/wom-circle.png" alt="WOM" />
      <h2>Acceso protegido</h2>
      <p class="sub">Inicia sesión con Google para consultar datos e editar información.</p>
      <button class="google-btn" :disabled="auth.loading" @click="signInWithGoogle">
        <span class="google-mark">G</span>
        {{ auth.loading ? 'Verificando sesión…' : 'Continuar con Google' }}
      </button>
      <p v-if="unauthorized" class="auth-error">Esta cuenta no está autorizada para modificar datos.</p>
      <p v-if="auth.error" class="auth-error">{{ auth.error }}</p>
      <button v-if="auth.user" class="btn sm auth-signout" @click="signOut">Cerrar sesión</button>
    </div>
  </div>
</template>
