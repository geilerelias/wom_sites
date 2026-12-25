import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import { load, loadRemoteEdits } from './store'
import { auth, initAuth } from './auth'
import { registerSW } from 'virtual:pwa-register'
import './styles.css'
async function bootstrap() {
  await load()
  await initAuth()
  if (auth.authorized) await loadRemoteEdits()
  createApp(App).use(router).mount('#app')
}

bootstrap()
registerSW({ immediate: true })
