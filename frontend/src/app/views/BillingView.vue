<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  IconLoader2,
  IconCheck,
  IconAlertCircle,
  IconAlertTriangle,
  IconExternalLink,
  IconRefresh,
  IconX,
  IconCreditCard,
  IconCalendar,
  IconArrowRight,
  IconGauge,
} from '@tabler/icons-vue'
import AppSidebar from '@/components/AppSidebar.vue'
import SiteHeader from '@/components/SiteHeader.vue'
import QuotaUsageCard from '@/components/QuotaUsageCard.vue'
import { SidebarInset, SidebarProvider } from '@/components/ui/sidebar'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Button } from '@/components/ui/button'
import { useBillingStore } from '@/app/stores/billing'
import { useAuthStore } from '@/app/stores/auth'
import { formatAmount, formatCents, formatInterval, formatDate } from '@/app/lib/billingFormat'
import { useBillingQuotas } from '@/app/composables/useBillingQuotas'
import { usePricingPlans } from '@/app/composables/usePricingPlans'
import { usePlanSwitch } from '@/app/composables/usePlanSwitch'

const billing = useBillingStore()
const auth = useAuthStore()

const { orderedQuotas, quotasLoading, fetchQuotas } = useBillingQuotas()
const { sub, currentPriceId, userPlan, currentPlan, billingAnnual, hasAnnualPrices, pricingPlans, switchPlans } = usePricingPlans()

const actionError = ref('')
const actionLoading = ref('')

onMounted(() => {
  billing.fetchSubscription()
  billing.fetchPlans({ isDefaultFree: false })
  fetchQuotas()
})

async function run(key, fn) {
  actionLoading.value = key
  actionError.value = ''
  try {
    await fn()
  } catch (e) {
    actionError.value = e.data?.detail ?? e.data?.non_field_errors?.[0] ?? 'Something went wrong.'
  } finally {
    actionLoading.value = ''
  }
}

const {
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
} = usePlanSwitch({ switchPlans, actionLoading })

const periodProgress = computed(() => {
  const s = billing.subscription
  if (!s?.current_period_start || !s?.current_period_end) return 0
  const start = new Date(s.current_period_start).getTime()
  const end = new Date(s.current_period_end).getTime()
  return Math.min(100, Math.max(0, Math.round(((Date.now() - start) / (end - start)) * 100)))
})

const statusConfig = {
  active: { label: 'Active', class: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30' },
  trialing: { label: 'Trial', class: 'bg-blue-500/15 text-blue-400 border-blue-500/30' },
  past_due: { label: 'Past due', class: 'bg-amber-500/15 text-amber-400 border-amber-500/30' },
  canceled: { label: 'Canceled', class: 'bg-red-500/15 text-red-400 border-red-500/30' },
  incomplete: { label: 'Incomplete', class: 'bg-zinc-500/15 text-zinc-400 border-zinc-500/30' },
  incomplete_expired: { label: 'Expired', class: 'bg-zinc-500/15 text-zinc-400 border-zinc-500/30' },
  unpaid: { label: 'Unpaid', class: 'bg-red-500/15 text-red-400 border-red-500/30' },
}

const FAQ_ITEMS = [
  {
    q: 'Can I cancel anytime?',
    a: 'Yes. Cancel at any time and your plan stays active until the end of the billing period. No questions asked.',
  },
  {
    q: 'What happens when I switch plans?',
    a: "Switching is immediate. Unused time on your current plan is credited and you're charged only the prorated difference.",
  },
  {
    q: 'Will I get an invoice?',
    a: 'Yes. All invoices are available in Manage Billing, powered by Stripe. You can download PDFs at any time.',
  },
  {
    q: 'Is my payment info secure?',
    a: 'Payments are processed by Stripe. We never store your card details on our servers.',
  },
]
</script>

<template>
  <SidebarProvider>
    <AppSidebar />
    <SidebarInset class="flex flex-col h-svh overflow-hidden">
      <SiteHeader title="Billing" />

      <ScrollArea class="flex-1 min-h-0">
        <div class="max-w-3xl mx-auto px-6 py-8 flex flex-col gap-10">
          <div
            v-if="billing.loadingSubscription && billing.loadingPlans"
            class="flex items-center justify-center py-24"
          >
            <IconLoader2 class="size-6 animate-spin text-muted-foreground" />
          </div>

          <template v-else>
            <section class="flex flex-col gap-3">
              <h2 class="text-sm font-medium text-muted-foreground uppercase tracking-widest">Current plan</h2>

              <div class="rounded-2xl border border-border bg-card/40 overflow-hidden">
                <div class="p-4 sm:p-6 flex flex-col gap-5">
                  <div class="flex items-start flex-wrap justify-between gap-3">
                    <div class="flex flex-col gap-2">
                      <div v-if="sub" class="flex items-center gap-2 flex-wrap">
                        <span
                          class="inline-flex items-center text-[11px] font-medium px-1.5 py-0.5 rounded border"
                          :class="
                            statusConfig[sub.status]?.class ?? 'bg-zinc-500/15 text-zinc-400 border-zinc-500/30'
                          "
                        >
                          {{ statusConfig[sub.status]?.label ?? sub.status }}
                        </span>
                      </div>
                      <p class="text-2xl font-bold tracking-tight">
                        {{ userPlan?.name ?? sub?.plan?.name ?? 'Free' }}
                      </p>
                      <p v-if="sub" class="text-sm text-muted-foreground">
                        <span class="text-foreground font-semibold text-lg">
                          {{ sub.price ? formatAmount(sub.price.amount, sub.price.amount_currency) : '' }}
                        </span>
                        {{
                          sub.price
                            ? formatInterval(sub.price.recurring_interval, sub.price.recurring_interval_count)
                            : ''
                        }}
                      </p>
                      <p v-if="!sub" class="text-xs text-muted-foreground">
                        {{ userPlan?.description ?? 'Free forever \xb7 No credit card required' }}
                      </p>
                    </div>

                    <Button
                      v-if="sub"
                      variant="outline"
                      size="sm"
                      class="gap-1.5 w-full sm:w-auto"
                      :disabled="actionLoading === 'portal'"
                      @click="run('portal', billing.openPortal)"
                    >
                      <IconLoader2 v-if="actionLoading === 'portal'" class="size-4 animate-spin" />
                      <IconExternalLink v-else class="size-4" />
                      Manage billing
                    </Button>
                  </div>

                  <ul v-if="currentPlan?.features?.length" class="flex flex-col gap-2">
                    <li
                      v-for="feat in currentPlan.features"
                      :key="feat.text"
                      class="flex items-start gap-2 text-xs"
                    >
                      <IconCheck v-if="feat.is_included" class="size-3.5 mt-0.5 shrink-0 text-emerald-400/80" />
                      <IconX v-else class="size-3.5 mt-0.5 shrink-0 text-muted-foreground/40" />
                      <span :class="feat.is_included ? 'text-muted-foreground' : 'text-muted-foreground/40'">
                        {{ feat.text }}
                      </span>
                    </li>
                  </ul>

                  <div
                    v-if="sub?.cancel_at_period_end"
                    class="flex items-center gap-2 text-sm text-amber-400 bg-amber-500/10 border border-amber-500/20 rounded-lg px-3 py-2.5"
                  >
                    <IconAlertTriangle class="size-4 shrink-0" />
                    <span>
                      Your subscription will cancel on
                      <strong>{{ formatDate(sub.current_period_end) }}</strong
                      >. You won't be charged again.
                    </span>
                  </div>

                  <div v-if="actionError" class="flex items-center gap-2 text-sm text-destructive">
                    <IconAlertCircle class="size-4 shrink-0" />
                    {{ actionError }}
                  </div>
                </div>

                <div
                  v-if="orderedQuotas.length"
                  class="border-t border-border/60 px-4 py-4 sm:px-6 sm:py-5 flex flex-col gap-4"
                >
                  <div class="flex items-center justify-between gap-3">
                    <h3 class="text-[11px] font-medium text-muted-foreground/70 uppercase tracking-widest inline-flex items-center gap-2">
                      <IconGauge class="size-3" />
                      Usage this period
                    </h3>
                    <span v-if="quotasLoading" class="inline-flex items-center gap-1.5 text-[11px] text-muted-foreground/60">
                      <IconLoader2 class="size-3 animate-spin" /> Refreshing
                    </span>
                  </div>
                  <div class="grid sm:grid-cols-2 gap-x-8 gap-y-4">
                    <QuotaUsageCard v-for="q in orderedQuotas" :key="q.metric" :quota="q" variant="row" />
                  </div>
                </div>

                <div
                  v-if="sub"
                  class="border-t border-border/60 px-4 py-3 sm:px-6 sm:py-4 bg-secondary/10 flex flex-col gap-3"
                >
                  <div
                    class="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between text-xs text-muted-foreground"
                  >
                    <span class="flex items-center gap-1.5">
                      <IconCalendar class="size-3.5" />
                      Billing period
                    </span>
                    <span>{{ formatDate(sub.current_period_start) }} → {{ formatDate(sub.current_period_end) }}</span>
                  </div>
                  <div class="h-1.5 rounded-full bg-secondary overflow-hidden">
                    <div
                      class="h-full rounded-full bg-primary transition-all"
                      :style="{ width: periodProgress + '%' }"
                    />
                  </div>
                  <div class="flex flex-wrap items-center justify-between gap-y-1 text-xs text-muted-foreground">
                    <span>{{ periodProgress }}% through current period</span>
                    <span v-if="!sub.cancel_at_period_end">Renews {{ formatDate(sub.current_period_end) }}</span>
                  </div>
                </div>

                <div
                  v-if="sub"
                  class="border-t border-border/60 px-4 py-3 sm:px-6 flex flex-wrap items-center gap-2"
                >
                  <Button
                    v-if="!sub.cancel_at_period_end"
                    variant="ghost"
                    size="sm"
                    class="w-full sm:w-auto text-destructive hover:text-destructive hover:bg-destructive/10 gap-1.5"
                    :disabled="!!actionLoading"
                    @click="run('cancel', billing.cancelSubscription)"
                  >
                    <IconLoader2 v-if="actionLoading === 'cancel'" class="size-4 animate-spin" />
                    Cancel subscription
                  </Button>
                  <Button
                    v-else
                    variant="ghost"
                    size="sm"
                    class="w-full sm:w-auto gap-1.5"
                    :disabled="!!actionLoading"
                    @click="run('renew', billing.renewSubscription)"
                  >
                    <IconLoader2 v-if="actionLoading === 'renew'" class="size-4 animate-spin" />
                    <IconRefresh v-else class="size-4" />
                    Resume subscription
                  </Button>
                  <span class="hidden sm:inline-flex items-center gap-1 text-xs text-muted-foreground/50 ml-auto">
                    <IconCreditCard class="size-3.5" />
                    Invoices and payment methods via Manage billing
                  </span>
                </div>
              </div>
            </section>

            <template v-if="!sub">
              <div class="flex flex-col gap-1.5">
                <h1 class="text-2xl font-bold tracking-tight">Upgrade your career</h1>
                <p class="text-sm text-muted-foreground">
                  Everything you need to track wins, generate promotion letters, and ace your next review.
                </p>
              </div>

              <div class="flex flex-col gap-5">
                <div v-if="hasAnnualPrices" class="flex items-center gap-3">
                  <div class="relative grid grid-cols-2 bg-secondary/30 border border-border rounded-full p-1 text-sm select-none">
                    <div
                      class="absolute top-1 bottom-1 left-1 rounded-full bg-card border border-border shadow-xs transition-transform duration-200 ease-out"
                      style="width: calc(50% - 4px)"
                      :class="billingAnnual ? 'translate-x-full' : 'translate-x-0'"
                    />
                    <button
                      class="relative z-10 px-5 py-1.5 rounded-full font-medium transition-colors duration-200 cursor-pointer"
                      :class="!billingAnnual ? 'text-foreground' : 'text-muted-foreground'"
                      @click="billingAnnual = false"
                    >
                      Monthly
                    </button>
                    <button
                      class="relative z-10 px-5 py-1.5 rounded-full font-medium transition-colors duration-200 cursor-pointer"
                      :class="billingAnnual ? 'text-foreground' : 'text-muted-foreground'"
                      @click="billingAnnual = true"
                    >
                      Annual
                    </button>
                  </div>
                </div>

                <div v-if="billing.loadingPlans" class="flex items-center gap-2 text-sm text-muted-foreground">
                  <IconLoader2 class="size-4 animate-spin" /> Loading plans...
                </div>

                <p v-else-if="pricingPlans.length === 0" class="text-sm text-muted-foreground">
                  No plans available yet.
                </p>

                <div v-else class="grid gap-4" :class="pricingPlans.length > 1 ? 'sm:grid-cols-2' : 'grid-cols-1'">
                  <div
                    v-for="plan in pricingPlans"
                    :key="plan.slug"
                    class="relative rounded-2xl border overflow-hidden flex flex-col"
                    :class="
                      plan.is_popular
                        ? 'border-primary/50 bg-primary/5 ring-1 ring-primary/20 shadow-lg shadow-primary/5'
                        : 'border-border bg-card/40'
                    "
                  >
                    <div
                      v-if="plan.is_popular"
                      class="bg-primary text-primary-foreground text-[11px] font-semibold px-3 py-1.5 text-center tracking-widest uppercase"
                    >
                      Most popular
                    </div>

                    <div class="p-5 flex flex-col gap-5 flex-1">
                      <div class="flex items-center gap-2 flex-wrap">
                        <p class="font-semibold text-base">{{ plan.name }}</p>
                      </div>

                      <div v-if="plan.display">
                        <div class="flex items-baseline gap-1.5">
                          <span class="text-3xl font-bold tracking-tight">
                            {{
                              plan.display.recurring_interval === 'year' && plan.annualPerMonth
                                ? formatAmount(plan.annualPerMonth, plan.display.amount_currency)
                                : formatAmount(plan.display.amount, plan.display.amount_currency)
                            }}
                          </span>
                          <span class="text-sm text-muted-foreground">/ month</span>
                        </div>
                        <p class="text-xs text-muted-foreground mt-1">
                          <template v-if="plan.display.recurring_interval === 'year'">
                            Billed {{ formatAmount(plan.display.amount, plan.display.amount_currency) }} annually
                          </template>
                          <template v-else>Billed monthly &middot; Cancel anytime</template>
                        </p>
                        <p v-if="plan.savingsPercent > 0 && plan.display.recurring_interval === 'year'" class="text-xs text-emerald-400 mt-0.5 font-medium">
                          Save {{ plan.savingsPercent }}% vs monthly
                        </p>
                        <p v-if="plan.display?.trial_period_days && auth.isTrialEligible" class="trial-badge mt-1.5">
                          ✦ {{ plan.display.trial_period_days }}-day free trial
                        </p>
                        <p v-if="plan.description" class="text-xs text-muted-foreground mt-3 leading-snug">
                          {{ plan.description }}
                        </p>
                      </div>

                      <ul v-if="plan.features?.length" class="flex flex-col gap-2.5">
                        <li v-for="feat in plan.features" :key="feat.text" class="flex items-start gap-2.5 text-sm">
                          <IconCheck v-if="feat.is_included" class="size-4 mt-0.5 shrink-0 text-emerald-400/80" />
                          <IconX v-else class="size-4 mt-0.5 shrink-0 text-muted-foreground/40" />
                          <span :class="feat.is_included ? 'text-muted-foreground' : 'text-muted-foreground/40'">
                            {{ feat.text }}
                          </span>
                        </li>
                      </ul>

                      <div class="mt-auto pt-1">
                        <Button
                          v-if="plan.display"
                          :variant="plan.is_popular ? 'default' : 'outline'"
                          class="w-full"
                          :disabled="!!actionLoading"
                          @click="
                            run('checkout_' + plan.display.price_id, () =>
                              billing.startCheckout(plan.display.price_id),
                            )
                          "
                        >
                          <IconLoader2
                            v-if="actionLoading === 'checkout_' + plan.display.price_id"
                            class="size-4 animate-spin mr-2"
                          />
                          {{
                            plan.display.trial_period_days && auth.isTrialEligible ? 'Start free trial' : 'Subscribe'
                          }}
                        </Button>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <div class="flex flex-wrap justify-center gap-x-6 gap-y-2 text-xs text-muted-foreground">
                <span class="flex items-center gap-1.5">
                  <IconCheck class="size-3.5 text-emerald-400" />
                  Cancel anytime
                </span>
                <span class="flex items-center gap-1.5">
                  <IconCheck class="size-3.5 text-emerald-400" />
                  Payments secured by Stripe
                </span>
                <span class="flex items-center gap-1.5">
                  <IconCheck class="size-3.5 text-emerald-400" />
                  Start tracking immediately
                </span>
              </div>
            </template>

            <template v-else>
              <section class="flex flex-col gap-5">
                <div class="flex items-center justify-between gap-3">
                  <h2 class="text-sm font-medium text-muted-foreground uppercase tracking-widest">Switch plan</h2>
                  <div
                    v-if="hasSwitchAnnualPrices"
                    class="flex bg-secondary/40 rounded-lg p-0.5 border border-border/50 text-xs"
                  >
                    <button
                      class="px-3 py-1 rounded-md font-medium transition-all duration-150 cursor-pointer"
                      :class="
                        !switchAnnual
                          ? 'bg-card text-foreground shadow-sm border border-border/60'
                          : 'text-muted-foreground hover:text-foreground'
                      "
                      @click="switchAnnual = false"
                    >
                      Monthly
                    </button>
                    <button
                      class="px-3 py-1 rounded-md font-medium transition-all duration-150 cursor-pointer"
                      :class="
                        switchAnnual
                          ? 'bg-card text-foreground shadow-sm border border-border/60'
                          : 'text-muted-foreground hover:text-foreground'
                      "
                      @click="switchAnnual = true"
                    >
                      Annual
                    </button>
                  </div>
                </div>

                <div v-if="billing.loadingPlans" class="flex items-center gap-2 text-sm text-muted-foreground">
                  <IconLoader2 class="size-4 animate-spin" /> Loading plans...
                </div>

                <p v-else-if="switchPlans.length === 0" class="text-sm text-muted-foreground">
                  No other plans to switch to.
                </p>

                <template v-else>
                  <div class="grid gap-4" :class="switchPlans.length > 1 ? 'sm:grid-cols-2' : 'grid-cols-1'">
                    <div
                      v-for="plan in switchPlans"
                      :key="plan.slug"
                      class="relative rounded-2xl border flex flex-col overflow-hidden transition-all duration-200"
                      :class="[
                        plan.isCurrent
                          ? 'border-primary/40 bg-primary/5'
                          : selectedPrice && plan.prices.some((p) => p.price_id === selectedPrice?.price_id)
                            ? 'border-primary/50 bg-card/60 ring-1 ring-primary/20'
                            : 'border-border bg-card/40',
                      ]"
                    >
                      <div
                        v-if="plan.is_popular && !plan.isCurrent"
                        class="bg-primary text-primary-foreground text-[10px] font-semibold px-3 py-1 text-center tracking-widest uppercase"
                      >
                        Most popular
                      </div>

                      <div class="p-5 flex flex-col gap-4 flex-1">
                        <div>
                          <div class="flex items-center gap-2">
                            <p class="font-semibold text-base">{{ plan.name }}</p>
                            <span
                              v-if="plan.isCurrent"
                              class="inline-flex items-center gap-1 text-[11px] text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-1.5 py-0.5 rounded-full"
                            >
                              <IconCheck class="size-3" /> Your plan
                            </span>
                          </div>
                          <p v-if="plan.description" class="text-xs text-muted-foreground mt-1">
                            {{ plan.description }}
                          </p>
                        </div>

                        <div v-if="getDisplayPrice(plan)">
                          <div class="flex items-baseline gap-1.5">
                            <span class="text-3xl font-bold tracking-tight">
                              {{
                                formatAmount(
                                  getDisplayPrice(plan).amount,
                                  getDisplayPrice(plan).amount_currency,
                                )
                              }}
                            </span>
                            <span class="text-sm text-muted-foreground">
                              / {{ getDisplayPrice(plan).recurring_interval }}
                            </span>
                          </div>
                          <p
                            v-if="
                              getDisplayPrice(plan).recurring_interval === 'year' && getSavingsPercent(plan) > 0
                            "
                            class="text-xs text-emerald-400 mt-0.5"
                          >
                            ≈
                            {{
                              formatAmount(
                                Number(getDisplayPrice(plan).amount) / 12,
                                getDisplayPrice(plan).amount_currency,
                              )
                            }}/mo &middot; Save {{ getSavingsPercent(plan) }}%
                          </p>
                        </div>

                        <ul v-if="plan.features?.length" class="flex flex-col gap-2 flex-1">
                          <li v-for="feat in plan.features" :key="feat.text" class="flex items-start gap-2 text-xs">
                            <IconCheck v-if="feat.is_included" class="size-3.5 mt-0.5 shrink-0 text-emerald-400/80" />
                            <IconX v-else class="size-3.5 mt-0.5 shrink-0 text-muted-foreground/40" />
                            <span :class="feat.is_included ? 'text-muted-foreground' : 'text-muted-foreground/40'">
                              {{ feat.text }}
                            </span>
                          </li>
                        </ul>

                        <div class="mt-auto pt-1">
                          <Button
                            v-if="plan.isCurrent && getDisplayPrice(plan)?.price_id === currentPriceId"
                            variant="outline"
                            size="sm"
                            class="w-full"
                            disabled
                          >
                            <IconCheck class="size-3.5 mr-1.5" /> Current plan
                          </Button>
                          <Button
                            v-else-if="selectedPrice?.price_id === getDisplayPrice(plan)?.price_id"
                            variant="outline"
                            size="sm"
                            class="w-full gap-1.5"
                            @click="clearSwitch"
                          >
                            <IconX class="size-4" /> Cancel selection
                          </Button>
                          <Button
                            v-else
                            :variant="plan.is_popular && !plan.isCurrent ? 'default' : 'outline'"
                            size="sm"
                            class="w-full gap-1.5"
                            :disabled="previewLoading && selectedPrice?.price_id !== getDisplayPrice(plan)?.price_id"
                            @click="selectForSwitch(getDisplayPrice(plan))"
                          >
                            <IconLoader2
                              v-if="previewLoading && selectedPrice?.price_id === getDisplayPrice(plan)?.price_id"
                              class="size-4 animate-spin"
                            />
                            Switch to {{ plan.name }}
                            <IconArrowRight v-if="!previewLoading" class="size-3.5" />
                          </Button>
                        </div>
                      </div>
                    </div>
                  </div>

                  <Transition
                    enter-active-class="transition-all duration-300 ease-out"
                    enter-from-class="opacity-0 -translate-y-1"
                    enter-to-class="opacity-100 translate-y-0"
                    leave-active-class="transition-all duration-200 ease-in"
                    leave-from-class="opacity-100 translate-y-0"
                    leave-to-class="opacity-0 -translate-y-1"
                  >
                    <div v-if="selectedPrice" class="rounded-2xl border border-primary/25 bg-primary/5 overflow-hidden">
                      <div class="px-5 py-4 border-b border-primary/10 flex items-center justify-between gap-3">
                        <div>
                          <p class="text-sm font-semibold">Switch to {{ getSelectedPlanName() }}</p>
                          <p class="text-xs text-muted-foreground mt-0.5">
                            {{ formatAmount(selectedPrice.amount, selectedPrice.amount_currency) }}
                            {{
                              formatInterval(selectedPrice.recurring_interval, selectedPrice.recurring_interval_count)
                            }}
                          </p>
                        </div>
                        <button
                          class="text-muted-foreground hover:text-foreground transition-colors cursor-pointer"
                          @click="clearSwitch"
                        >
                          <IconX class="size-4" />
                        </button>
                      </div>

                      <div class="p-5 flex flex-col gap-4">
                        <div v-if="previewLoading" class="flex items-center gap-2 text-sm text-muted-foreground">
                          <IconLoader2 class="size-4 animate-spin" /> Calculating proration...
                        </div>

                        <template v-else-if="preview">
                          <div class="flex flex-col gap-1.5 text-sm">
                            <p class="text-xs text-muted-foreground uppercase tracking-widest mb-1">
                              What you'll pay now
                            </p>
                            <div
                              v-for="line in preview.proration_lines"
                              :key="line.description"
                              class="flex justify-between text-muted-foreground"
                            >
                              <span class="text-xs">{{ line.description }}</span>
                              <span class="text-xs font-mono">{{ formatCents(line.amount, preview.currency) }}</span>
                            </div>
                            <div class="border-t border-border mt-1 pt-2 flex justify-between font-semibold">
                              <span>Due now</span>
                              <span>{{ formatCents(preview.amount_due, preview.currency) }}</span>
                            </div>
                          </div>

                          <p class="text-xs text-muted-foreground">
                            Your plan switches immediately. Unused time on your current plan is credited back.
                          </p>

                          <div v-if="switchError" class="flex items-center gap-2 text-xs text-destructive">
                            <IconAlertCircle class="size-3.5 shrink-0" />
                            {{ switchError }}
                          </div>

                          <div class="flex items-center gap-2">
                            <Button size="sm" :disabled="actionLoading === 'switch'" @click="confirmSwitch">
                              <IconLoader2 v-if="actionLoading === 'switch'" class="size-4 animate-spin mr-1.5" />
                              Confirm switch
                            </Button>
                            <Button variant="ghost" size="sm" @click="clearSwitch">Cancel</Button>
                          </div>
                        </template>

                        <div v-else-if="switchError" class="flex items-center gap-2 text-xs text-destructive">
                          <IconAlertCircle class="size-3.5 shrink-0" />
                          {{ switchError }}
                        </div>
                      </div>
                    </div>
                  </Transition>
                </template>
              </section>
            </template>

            <section class="flex flex-col gap-4 pb-4">
              <h2 class="text-sm font-medium text-muted-foreground uppercase tracking-widest">Common questions</h2>
              <div class="grid gap-4 sm:grid-cols-2">
                <div
                  v-for="faq in FAQ_ITEMS"
                  :key="faq.q"
                  class="rounded-xl border border-border bg-card/20 p-4"
                >
                  <p class="text-sm font-medium mb-1">{{ faq.q }}</p>
                  <p class="text-xs text-muted-foreground leading-relaxed">{{ faq.a }}</p>
                </div>
              </div>
            </section>
          </template>
        </div>
      </ScrollArea>
    </SidebarInset>
  </SidebarProvider>
</template>
