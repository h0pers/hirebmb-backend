import { createApp } from 'vue'
import posthog from 'posthog-js'
import '@/assets/styles/style.css'
import 'vue-sonner/style.css'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import { initTheme } from './lib/theme.js'

if (import.meta.env.VITE_POSTHOG_API_KEY) {
  posthog.init(import.meta.env.VITE_POSTHOG_API_KEY, {
    api_host: import.meta.env.VITE_POSTHOG_HOST || 'https://eu.i.posthog.com',
    defaults: '2026-01-30',
  })
}

initTheme()

const pinia = createPinia()
const app = createApp(App)

app.use(pinia)
app.use(router)
app.mount('#app')
