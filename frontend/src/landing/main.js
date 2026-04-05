import { createApp } from 'vue'
import '../style.css'
import MobileNav from './components/MobileNav.vue'

const mobileNavEl = document.getElementById('mobile-nav')
if (mobileNavEl) {
  createApp(MobileNav).mount(mobileNavEl)
}
