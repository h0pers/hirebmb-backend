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
  IconLock,
  IconSparkles,
  IconChartBar,
  IconFileExport,
} from '@tabler/icons-vue'
import AppSidebar from '@/components/AppSidebar.vue'
import SiteHeader from '@/components/SiteHeader.vue'
import { SidebarInset, SidebarProvider } from '@/components/ui/sidebar'
import { Button } from '@/components/ui/button'
import { useBillingStore } from '@/app/stores/billing'

const billing = useBillingStore()

onMounted(() => {
  billing.fetchSubscription()
  billing.fetchProducts()
})

// ─── Helpers ──────────────────────────────────────────────────────────────────
function formatAmount(unitAmount, currency) {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: currency ?? 'usd',
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  }).format(unitAmount / 100)
}

function formatInterval(interval, intervalCount) {
  return intervalCount === 1 ? `per ${interval}` : `every ${intervalCount} ${interval}s`
}

function formatDate(isoString) {
  if (!isoString) return '-'
  return new Date(isoString).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })
}

// Period progress (0–100)
const periodProgress = computed(() => {
  const sub = billing.subscription
  if (!sub?.current_period_start || !sub?.current_period_end) return 0
  const start = new Date(sub.current_period_start).getTime()
  const end = new Date(sub.current_period_end).getTime()
  const now = Date.now()
  return Math.min(100, Math.max(0, Math.round(((now - start) / (end - start)) * 100)))
})

const statusConfig = {
  active: { label: 'Active', class: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30' },
  trialing: { label: 'Trial', class: 'bg-blue-500/15 text-blue-400 border-blue-500/30' },
  past_due: { label: 'Past due', class: 'bg-amber-500/15 text-amber-400 border-amber-500/30' },
  canceled: { label: 'Canceled', class: 'bg-red-500/15 text-red-400 border-red-500/30' },
  incomplete: { label: 'Incomplete', class: 'bg-zinc-500/15 text-zinc-400 border-zinc-500/30' },
  incomplete_expired: {
    label: 'Expired',
    class: 'bg-zinc-500/15 text-zinc-400 border-zinc-500/30',
  },
  unpaid: { label: 'Unpaid', class: 'bg-red-500/15 text-red-400 border-red-500/30' },
}

const sub = computed(() => billing.subscription)
const currentPriceId = computed(() => sub.value?.price?.price_id ?? null)

// Products grouped for the switch/subscribe section
const planProducts = computed(() =>
  billing.products.map((product) => ({
    ...product,
    prices: product.prices ?? [],
    isCurrent: (product.prices ?? []).some((p) => p.price_id === currentPriceId.value),
  })),
)

// ─── Actions ──────────────────────────────────────────────────────────────────
const actionError = ref('')
const actionLoading = ref('')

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

// ─── Inline plan switch + preview ─────────────────────────────────────────────
const selectedPrice = ref(null)
const preview = ref(null)
const previewLoading = ref(false)
const switchError = ref('')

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

function clearSwitch() {
  selectedPrice.value = null
  preview.value = null
  switchError.value = ''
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
      // Payment confirmed — poll until Django webhook syncs status to active.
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
</script>

<template>
  <SidebarProvider>
    <AppSidebar />
    <SidebarInset>
      <SiteHeader title="Billing" />

      <div class="max-w-3xl mx-auto px-6 py-8 flex flex-col gap-12">
        <!-- ── Loading ─────────────────────────────────────────────────── -->
        <div
          v-if="billing.loadingSubscription && billing.loadingProducts"
          class="flex items-center justify-center py-24"
        >
          <IconLoader2 class="size-6 animate-spin text-muted-foreground" />
        </div>

        <template v-else>
          <!-- ═══════════════════════════════════════════════════════════ -->
          <!-- CURRENT PLAN                                               -->
          <!-- ═══════════════════════════════════════════════════════════ -->
          <section class="flex flex-col gap-3">
            <h2 class="text-sm font-medium text-muted-foreground uppercase tracking-widest">Current plan</h2>

            <!-- No subscription – conversion-focused card -->
            <div v-if="!sub" class="rounded-2xl border border-amber-500/20 bg-card/40 overflow-hidden">
              <!-- Top strip -->
              <div
                class="bg-amber-500/8 border-b border-amber-500/15 px-5 py-2.5 flex items-center justify-between gap-3"
              >
                <p class="text-xs font-medium text-amber-400 flex items-center gap-1.5">
                  <IconLock class="size-3.5" />
                  You're on the Free plan - most features are locked
                </p>
                <Button
                  variant="outline"
                  size="sm"
                  class="gap-1.5 shrink-0 h-7 text-xs border-white/10"
                  :disabled="actionLoading === 'portal'"
                  @click="run('portal', billing.openPortal)"
                >
                  <IconLoader2 v-if="actionLoading === 'portal'" class="size-3.5 animate-spin" />
                  <IconExternalLink v-else class="size-3.5" />
                  Manage billing
                </Button>
              </div>

              <div class="p-5 flex flex-col gap-5">
                <!-- Fake usage bar – achievement limit -->
                <div class="flex flex-col gap-2">
                  <div class="flex items-center justify-between text-sm">
                    <span class="font-medium">Achievements tracked</span>
                    <span class="text-amber-400 font-semibold text-xs">10 / 10 used</span>
                  </div>
                  <div class="h-2 rounded-full bg-secondary overflow-hidden">
                    <div class="h-full w-full rounded-full bg-amber-400" />
                  </div>
                  <p class="text-xs text-muted-foreground">
                    You've hit the free plan limit. Upgrade to track unlimited achievements.
                  </p>
                </div>

                <!-- Locked features grid -->
                <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div
                    v-for="feat in [
                      {
                        icon: IconSparkles,
                        label: 'AI Promotion Writer',
                        desc: 'Generate evidence-backed promo letters in one click',
                      },
                      {
                        icon: IconChartBar,
                        label: 'Analytics & Insights',
                        desc: 'Track skill trends and career velocity over time',
                      },
                      {
                        icon: IconFileExport,
                        label: 'PDF & CSV Export',
                        desc: 'Export your wins for performance reviews',
                      },
                    ]"
                    :key="feat.label"
                    class="relative rounded-xl border border-border/50 bg-secondary/20 p-3.5 flex flex-col gap-2 overflow-hidden"
                  >
                    <!-- Blurred lock overlay -->
                    <div
                      class="absolute inset-0 flex items-center justify-center bg-background/40 backdrop-blur-[1px] rounded-xl"
                    >
                      <div class="flex flex-col items-center gap-1">
                        <IconLock class="size-4 text-muted-foreground/60" />
                        <span class="text-[10px] text-muted-foreground/60 font-medium">Upgrade to unlock</span>
                      </div>
                    </div>
                    <component :is="feat.icon" class="size-4 text-muted-foreground/40" />
                    <p class="text-xs font-medium text-muted-foreground/40">{{ feat.label }}</p>
                    <p class="text-[11px] text-muted-foreground/30 leading-snug">{{ feat.desc }}</p>
                  </div>
                </div>

                <!-- CTA -->
                <div class="flex items-center gap-3 pt-1">
                  <p class="text-xs text-muted-foreground flex-1">
                    <span class="text-foreground font-medium">Join developers</span> who use hirebmb to land promotions
                    and ace performance reviews.
                  </p>
                  <p class="text-xs text-muted-foreground whitespace-nowrap">Cancel anytime.</p>
                </div>
              </div>
            </div>

            <!-- Active subscription hero card -->
            <div v-else class="rounded-2xl border border-border bg-card/40 overflow-hidden">
              <!-- Top section -->
              <div class="p-6 flex flex-col gap-5">
                <div class="flex items-start justify-between gap-4">
                  <!-- Plan name + status -->
                  <div class="flex flex-col gap-2">
                    <div class="flex items-center gap-2 flex-wrap">
                      <span
                        class="inline-flex items-center text-[11px] font-medium px-1.5 py-0.5 rounded border"
                        :class="statusConfig[sub.status]?.class ?? 'bg-zinc-500/15 text-zinc-400 border-zinc-500/30'"
                      >
                        {{ statusConfig[sub.status]?.label ?? sub.status }}
                      </span>
                    </div>
                    <p class="text-2xl font-bold tracking-tight">
                      {{ sub.product?.name ?? 'Plan' }}
                    </p>
                    <p class="text-sm text-muted-foreground">
                      <span class="text-foreground font-semibold text-lg">
                        {{ sub.price ? formatAmount(sub.price.unit_amount, sub.price.currency) : '' }}
                      </span>
                      {{
                        sub.price
                          ? formatInterval(sub.price.recurring_interval, sub.price.recurring_interval_count)
                          : ''
                      }}
                    </p>
                  </div>

                  <!-- Manage billing -->
                  <Button
                    variant="outline"
                    size="sm"
                    class="gap-1.5 shrink-0"
                    :disabled="actionLoading === 'portal'"
                    @click="run('portal', billing.openPortal)"
                  >
                    <IconLoader2 v-if="actionLoading === 'portal'" class="size-4 animate-spin" />
                    <IconExternalLink v-else class="size-4" />
                    Manage billing
                  </Button>
                </div>

                <!-- Cancel warning -->
                <div
                  v-if="sub.cancel_at_period_end"
                  class="flex items-center gap-2 text-sm text-amber-400 bg-amber-500/10 border border-amber-500/20 rounded-lg px-3 py-2.5"
                >
                  <IconAlertTriangle class="size-4 shrink-0" />
                  <span
                    >Your subscription will cancel on <strong>{{ formatDate(sub.current_period_end) }}</strong
                    >. You won't be charged again.</span
                  >
                </div>

                <!-- Action error -->
                <div v-if="actionError" class="flex items-center gap-2 text-sm text-destructive">
                  <IconAlertCircle class="size-4 shrink-0" />
                  {{ actionError }}
                </div>
              </div>

              <!-- Billing period row with progress bar -->
              <div class="border-t border-border/60 px-6 py-4 bg-secondary/10 flex flex-col gap-3">
                <div class="flex items-center justify-between text-xs text-muted-foreground">
                  <span class="flex items-center gap-1.5">
                    <IconCalendar class="size-3.5" />
                    Billing period
                  </span>
                  <span>{{ formatDate(sub.current_period_start) }} → {{ formatDate(sub.current_period_end) }}</span>
                </div>
                <div class="h-1.5 rounded-full bg-secondary overflow-hidden">
                  <div class="h-full rounded-full bg-primary transition-all" :style="{ width: periodProgress + '%' }" />
                </div>
                <div class="flex items-center justify-between text-xs text-muted-foreground">
                  <span>{{ periodProgress }}% through current period</span>
                  <span v-if="!sub.cancel_at_period_end">Renews {{ formatDate(sub.current_period_end) }}</span>
                </div>
              </div>

              <!-- Actions row -->
              <div class="border-t border-border/60 px-6 py-3 flex items-center gap-2">
                <Button
                  v-if="!sub.cancel_at_period_end"
                  variant="ghost"
                  size="sm"
                  class="text-destructive hover:text-destructive hover:bg-destructive/10 gap-1.5"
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
                  class="gap-1.5"
                  :disabled="!!actionLoading"
                  @click="run('renew', billing.renewSubscription)"
                >
                  <IconLoader2 v-if="actionLoading === 'renew'" class="size-4 animate-spin" />
                  <IconRefresh v-else class="size-4" />
                  Resume subscription
                </Button>
                <span class="text-xs text-muted-foreground/50 ml-auto">
                  <IconCreditCard class="size-3.5 inline mr-1" />
                  Invoices and payment methods via Manage billing
                </span>
              </div>
            </div>
          </section>

          <!-- ═══════════════════════════════════════════════════════════ -->
          <!-- PLAN SELECTION                                             -->
          <!-- ═══════════════════════════════════════════════════════════ -->
          <section class="flex flex-col gap-4">
            <h2 class="text-sm font-medium text-muted-foreground uppercase tracking-widest">
              {{ sub ? 'Switch plan' : 'Choose a plan' }}
            </h2>

            <div v-if="billing.loadingProducts" class="flex items-center gap-2 text-sm text-muted-foreground">
              <IconLoader2 class="size-4 animate-spin" /> Loading plans...
            </div>

            <div v-else-if="planProducts.length === 0" class="text-sm text-muted-foreground">
              {{ sub ? 'No other plans to switch to.' : 'No plans available yet.' }}
            </div>

            <!-- One card per product -->
            <div v-else class="flex flex-col gap-4">
              <div
                v-for="(product, idx) in planProducts"
                :key="product.id"
                class="relative rounded-2xl border overflow-hidden transition-all"
                :class="product.isCurrent ? 'border-primary/50 bg-primary/5' : 'border-border bg-card/40'"
              >
                <!-- Popular badge (second product) -->
                <div
                  v-if="idx === 1 && !product.isCurrent"
                  class="absolute top-0 right-0 bg-primary text-primary-foreground text-[10px] font-semibold px-2.5 py-1 rounded-bl-xl tracking-wide"
                >
                  POPULAR
                </div>

                <div class="p-5 flex flex-col gap-4">
                  <!-- Product name + description -->
                  <div class="flex items-start justify-between gap-2">
                    <div>
                      <div class="flex items-center gap-2">
                        <p class="font-semibold">{{ product.name }}</p>
                        <span
                          v-if="product.isCurrent"
                          class="inline-flex items-center gap-1 text-[11px] text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-1.5 py-0.5 rounded"
                        >
                          <IconCheck class="size-3" /> Current plan
                        </span>
                      </div>
                      <p v-if="product.description" class="text-xs text-muted-foreground mt-1">
                        {{ product.description }}
                      </p>
                    </div>
                  </div>

                  <!-- Prices in a row -->
                  <div class="grid gap-3" :class="product.prices.length > 1 ? 'sm:grid-cols-2' : 'grid-cols-1'">
                    <div
                      v-for="price in product.prices"
                      :key="price.price_id"
                      class="rounded-xl border p-4 flex flex-col gap-3 transition-colors"
                      :class="
                        selectedPrice?.price_id === price.price_id
                          ? 'border-primary/40 bg-secondary/30'
                          : price.price_id === currentPriceId
                            ? 'border-primary/20 bg-primary/5'
                            : 'border-border/60 bg-secondary/10'
                      "
                    >
                      <!-- Price amount -->
                      <div>
                        <div class="flex items-baseline gap-1">
                          <span class="text-2xl font-bold tracking-tight">
                            {{ formatAmount(price.unit_amount, price.currency) }}
                          </span>
                          <span class="text-sm text-muted-foreground">
                            {{ formatInterval(price.recurring_interval, price.recurring_interval_count) }}
                          </span>
                        </div>
                        <p v-if="price.nickname" class="text-xs text-muted-foreground mt-0.5">
                          {{ price.nickname }}
                        </p>
                      </div>

                      <!-- CTA per price -->
                      <Button
                        v-if="price.price_id === currentPriceId"
                        variant="outline"
                        size="sm"
                        class="w-full"
                        disabled
                      >
                        Current
                      </Button>
                      <Button
                        v-else-if="!sub"
                        size="sm"
                        class="w-full"
                        :disabled="!!actionLoading"
                        @click="run('checkout_' + price.price_id, () => billing.startCheckout(price.price_id))"
                      >
                        <IconLoader2
                          v-if="actionLoading === 'checkout_' + price.price_id"
                          class="size-4 animate-spin"
                        />
                        Get started
                      </Button>
                      <Button
                        v-else-if="selectedPrice?.price_id !== price.price_id"
                        variant="outline"
                        size="sm"
                        class="w-full"
                        :disabled="previewLoading"
                        @click="selectForSwitch(price)"
                      >
                        <IconLoader2
                          v-if="previewLoading && selectedPrice?.price_id === price.price_id"
                          class="size-4 animate-spin"
                        />
                        Switch to this
                      </Button>
                      <Button v-else variant="outline" size="sm" class="w-full gap-1.5" @click="clearSwitch">
                        <IconX class="size-4" />
                        Cancel
                      </Button>
                    </div>
                  </div>
                </div>

                <!-- Inline proration preview (spans full card width) -->
                <div
                  v-if="product.prices.some((p) => p.price_id === selectedPrice?.price_id)"
                  class="border-t border-border/60 bg-secondary/20 p-5 flex flex-col gap-4"
                >
                  <div v-if="previewLoading" class="flex items-center gap-2 text-sm text-muted-foreground">
                    <IconLoader2 class="size-4 animate-spin" /> Calculating proration...
                  </div>

                  <template v-else-if="preview">
                    <div class="flex flex-col gap-1.5 text-sm">
                      <p class="text-xs text-muted-foreground uppercase tracking-widest mb-1">What you'll pay now</p>
                      <div
                        v-for="line in preview.proration_lines"
                        :key="line.id"
                        class="flex justify-between text-muted-foreground"
                      >
                        <span class="text-xs">{{ line.description }}</span>
                        <span class="text-xs font-mono">{{ formatAmount(line.amount, preview.currency) }}</span>
                      </div>
                      <div class="border-t border-border mt-1 pt-2 flex justify-between font-semibold">
                        <span>Due now</span>
                        <span>{{ formatAmount(preview.amount_due, preview.currency) }}</span>
                      </div>
                    </div>

                    <p class="text-xs text-muted-foreground">
                      Your plan switches immediately. Unused time on your current plan is credited back.
                    </p>

                    <div v-if="switchError" class="flex items-center gap-2 text-xs text-destructive">
                      <IconAlertCircle class="size-3.5 shrink-0" />
                      {{ switchError }}
                    </div>

                    <Button
                      size="sm"
                      class="w-full sm:w-auto"
                      :disabled="actionLoading === 'switch'"
                      @click="confirmSwitch"
                    >
                      <IconLoader2 v-if="actionLoading === 'switch'" class="size-4 animate-spin" />
                      Confirm switch
                    </Button>
                  </template>

                  <div v-else-if="switchError" class="flex items-center gap-2 text-xs text-destructive">
                    <IconAlertCircle class="size-3.5 shrink-0" />
                    {{ switchError }}
                  </div>
                </div>
              </div>
            </div>
          </section>

          <!-- ═══════════════════════════════════════════════════════════ -->
          <!-- FAQ                                                        -->
          <!-- ═══════════════════════════════════════════════════════════ -->
          <section class="flex flex-col gap-4 pb-4">
            <h2 class="text-sm font-medium text-muted-foreground uppercase tracking-widest">Common questions</h2>
            <div class="grid gap-4 sm:grid-cols-2">
              <div
                v-for="faq in [
                  {
                    q: 'Can I cancel anytime?',
                    a: 'Yes. Cancel at any time and your plan stays active until the end of the billing period. No questions asked.',
                  },
                  {
                    q: 'What happens when I switch plans?',
                    a: 'Switching is immediate. Unused time on your current plan is credited and you\'re charged only the prorated difference.',
                  },
                  {
                    q: 'Will I get an invoice?',
                    a: 'Yes. All invoices are available in Manage Billing, powered by Stripe. You can download PDFs at any time.',
                  },
                  {
                    q: 'Is my payment info secure?',
                    a: 'Payments are processed by Stripe. We never store your card details on our servers.',
                  },
                ]"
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
    </SidebarInset>
  </SidebarProvider>
</template>
