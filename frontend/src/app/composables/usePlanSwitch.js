import { ref, shallowRef, computed } from 'vue'
import { useBillingStore } from '@/app/stores/billing'

export function usePlanSwitch({ switchPlans, actionLoading }) {
  const billing = useBillingStore()

  const switchAnnual = ref(true)

  const hasSwitchAnnualPrices = computed(() =>
    switchPlans.value.some((p) => p.prices.some((pr) => pr.recurring_interval === 'year')),
  )

  function getDisplayPrice(plan) {
    const period = switchAnnual.value ? 'year' : 'month'
    return plan.prices.find((p) => p.recurring_interval === period) ?? plan.prices[0] ?? null
  }

  function getSavingsPercent(plan) {
    const monthly = plan.prices.find((p) => p.recurring_interval === 'month')
    const annual = plan.prices.find((p) => p.recurring_interval === 'year')
    if (!monthly || !annual) return 0
    const monthlyAmount = Number(monthly.amount)
    const annualPerMonth = Number(annual.amount) / 12
    return Math.round(((monthlyAmount - annualPerMonth) / monthlyAmount) * 100)
  }

  const selectedPrice = shallowRef(null)
  const preview = shallowRef(null)
  const previewLoading = ref(false)
  const switchError = ref('')

  function getSelectedPlanName() {
    if (!selectedPrice.value) return ''
    return (
      switchPlans.value.find((p) => p.prices.some((pr) => pr.price_id === selectedPrice.value?.price_id))?.name ?? ''
    )
  }

  function clearSwitch() {
    selectedPrice.value = null
    preview.value = null
    switchError.value = ''
  }

  async function selectForSwitch(price) {
    if (selectedPrice.value?.price_id === price.price_id) {
      clearSwitch()
      return
    }
    selectedPrice.value = price
    preview.value = null
    switchError.value = ''
    previewLoading.value = true
    try {
      preview.value = await billing.previewSwitch(price.price_id)
    } catch (e) {
      switchError.value = e.data?.detail ?? 'Could not load preview.'
    } finally {
      previewLoading.value = false
    }
  }

  async function confirmSwitch() {
    actionLoading.value = 'switch'
    switchError.value = ''
    try {
      const result = await billing.switchSubscription(selectedPrice.value.price_id)
      if (result.client_secret) {
        const { loadStripe } = await import('@stripe/stripe-js')
        const stripe = await loadStripe(import.meta.env.VITE_STRIPE_PUBLISHABLE_KEY)
        if (!stripe) {
          switchError.value = 'Payment provider failed to load. Check VITE_STRIPE_PUBLISHABLE_KEY.'
          return
        }
        const { error } = await stripe.handleNextAction({ clientSecret: result.client_secret })
        if (error) {
          switchError.value = error.message ?? '3D Secure authentication failed.'
          return
        }
        await billing.pollUntilActive()
      } else {
        await billing.fetchSubscription()
      }
      clearSwitch()
    } catch (e) {
      switchError.value = e.data?.detail ?? e.data?.non_field_errors?.[0] ?? e.message ?? 'Switch failed.'
    } finally {
      actionLoading.value = ''
    }
  }

  return {
    switchAnnual,
    hasSwitchAnnualPrices,
    getDisplayPrice,
    getSavingsPercent,
    getSelectedPlanName,
    selectedPrice,
    preview,
    previewLoading,
    switchError,
    selectForSwitch,
    clearSwitch,
    confirmSwitch,
  }
}
