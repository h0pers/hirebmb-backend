import { ref, computed } from 'vue'
import { useBillingStore } from '@/app/stores/billing'
import { useAuthStore } from '@/app/stores/auth'

function flattenPlan(plan) {
  const products = (plan.products ?? []).filter((p) => p.is_active !== false)
  const prices = products.flatMap((p) => p.prices ?? [])
  const features = products.find((p) => (p.features ?? []).length > 0)?.features ?? []
  const is_popular = products.some((p) => p.is_popular)
  return { ...plan, products, prices, features, is_popular }
}

export function usePricingPlans() {
  const billing = useBillingStore()
  const auth = useAuthStore()

  const sub = computed(() => billing.subscription)
  const currentPriceId = computed(() => sub.value?.price?.price_id ?? null)
  const userPlan = computed(() => auth.user?.plan ?? null)

  const purchasablePlans = computed(() =>
    billing.plans.map(flattenPlan).filter((p) => !p.is_default_free && p.prices.length > 0),
  )

  const currentPlan = computed(() => {
    const slug = userPlan.value?.slug
    if (slug) {
      const bySlug = purchasablePlans.value.find((p) => p.slug === slug)
      if (bySlug) return bySlug
    }
    return purchasablePlans.value.find((p) => p.prices.some((pr) => pr.price_id === currentPriceId.value)) ?? null
  })

  const billingAnnual = ref(true)

  const hasAnnualPrices = computed(() =>
    purchasablePlans.value.some((p) => p.prices.some((pr) => pr.recurring_interval === 'year')),
  )

  const pricingPlans = computed(() =>
    purchasablePlans.value.map((plan) => {
      const monthly = plan.prices.find((p) => p.recurring_interval === 'month') ?? null
      const annual = plan.prices.find((p) => p.recurring_interval === 'year') ?? null
      const display = (billingAnnual.value && annual ? annual : monthly) ?? annual ?? plan.prices[0]
      const annualPerMonth = annual ? Number(annual.amount) / 12 : null
      const savingsPercent =
        monthly && annual
          ? Math.round((1 - Number(annual.amount) / 12 / Number(monthly.amount)) * 100)
          : 0
      return {
        ...plan,
        display,
        monthly,
        annual,
        annualPerMonth,
        savingsPercent,
        isCurrent:
          plan.slug === userPlan.value?.slug ||
          plan.prices.some((p) => p.price_id === currentPriceId.value),
      }
    }),
  )

  const switchPlans = computed(() =>
    purchasablePlans.value.map((plan) => ({
      ...plan,
      isCurrent:
        plan.slug === userPlan.value?.slug ||
        plan.prices.some((p) => p.price_id === currentPriceId.value),
    })),
  )

  return {
    sub,
    currentPriceId,
    userPlan,
    currentPlan,
    billingAnnual,
    hasAnnualPrices,
    pricingPlans,
    switchPlans,
  }
}
