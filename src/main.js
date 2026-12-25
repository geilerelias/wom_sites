import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import { load } from './store'
import { registerSW } from 'virtual:pwa-register'
import './styles.css'
load()
createApp(App).use(router).mount('#app')
registerSW({ immediate: true })
