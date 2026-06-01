import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '@/app/lib/api'

export const useBillingStore = defineStore('billing', () => {
  const subscription = ref(null)
  const plans = ref([])
  const loadingSubscription = ref(false)
  const loadingPlans = ref(false)
  const error = ref(null)

  async function fetchSubscription() {
    loadingSubscription.value = true
    error.value = null
    try {
      subscription.value = await api.get('/payments/subscription/')
    } catch (e) {
      if (e.status === 404) {
        subscription.value = null
      } else {
        error.value = e
      }
    } finally {
      loadingSubscription.value = false
    }
  }

  async function fetchPlans({ isDefaultFree } = {}) {
    loadingPlans.value = true
    try {
      const params = isDefaultFree !== undefined ? `?is_default_free=${isDefaultFree}` : ''
      const data = await api.get(`/payments/plans/${params}`)
      plans.value = Array.isArray(data) ? data : (data.results ?? [])
    } catch (e) {
      error.value = e
    } finally {
      loadingPlans.value = false
    }
  }

  async function startCheckout(priceId) {
    const { checkout_url } = await api.post('/payments/checkout/', { price_id: priceId })
    window.location.href = checkout_url
  }

  async function openPortal() {
    const { portal_url } = await api.post('/payments/customer-portal/', {})
    window.location.href = portal_url
  }

  async function cancelSubscription() {
    await api.post('/payments/subscription/cancel/', {})
    await fetchSubscription()
  }

  async function renewSubscription() {
    await api.post('/payments/subscription/renew/', {})
    await fetchSubscription()
  }

  async function switchSubscription(priceId) {
    const updated = await api.post('/payments/subscription/switch/', { price_id: priceId })
    subscription.value = updated
    return updated
  }

  async function pollUntilActive(maxAttempts = 6, intervalMs = 2000) {
    for (let i = 0; i < maxAttempts; i++) {
      await new Promise((r) => setTimeout(r, intervalMs))
      try {
        const data = await api.get('/payments/subscription/')
        subscription.value = data
        if (data.status === 'active') return
      } catch (e) {
        if (e.status !== 404) throw e
        // still incomplete — keep polling
      }
    }
  }

  async function previewSwitch(priceId) {
    return await api.get(`/payments/subscription/switch/preview/?price_id=${priceId}`)
  }

  const isPremium = computed(() => subscription.value?.status === 'active')

  return {
    subscription,
    plans,
    loadingSubscription,
    loadingPlans,
    error,
    isPremium,
    fetchSubscription,
    fetchPlans,
    startCheckout,
    openPortal,
    cancelSubscription,
    renewSubscription,
    switchSubscription,
    pollUntilActive,
    previewSwitch,
  }
})
