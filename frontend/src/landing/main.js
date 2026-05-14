import { createApp } from 'vue'
import '@/assets/styles/style.css'
import './assets/styles/landing.css'
import AiChatDemo from './components/AiChatDemo.vue'
import MobileNav from './components/MobileNav.vue'
import PricingToggle from './components/PricingToggle.vue'
import { initPostHog } from '@/lib/posthog.js'

initPostHog()

const mobileNavEl = document.getElementById('mobile-nav')
if (mobileNavEl) {
  createApp(MobileNav).mount(mobileNavEl)
}

const pricingToggleEl = document.getElementById('pricing-toggle')
if (pricingToggleEl) {
  createApp(PricingToggle).mount(pricingToggleEl)
}

const chatDemoEl = document.getElementById('ai-chat-demo')
if (chatDemoEl) {
  createApp(AiChatDemo, {
    signupUrl: chatDemoEl.dataset.signupUrl,
  }).mount(chatDemoEl)
}
