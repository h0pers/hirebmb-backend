import { createApp } from 'vue'
import '@/assets/styles/style.css'
import 'vue-sonner/style.css'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import { initTheme } from './lib/theme.js'
import { initPostHog } from '@/lib/posthog.js'

initPostHog()
initTheme()

const pinia = createPinia()
const app = createApp(App)

app.use(pinia)
app.use(router)
app.mount('#app')
