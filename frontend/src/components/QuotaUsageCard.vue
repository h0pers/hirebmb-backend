<script setup>
import { computed, toRef } from 'vue'
import { IconInfinity, IconLock, IconClock, IconAlertTriangle } from '@tabler/icons-vue'
import { Progress } from '@/components/ui/progress'
import {
  METRIC_META,
  formatPeriod,
  formatPeriodFull,
  formatResetDate,
  severity,
  severityStyles,
  useLiveCountdown,
} from '@/app/lib/quota'

const props = defineProps({
  quota: { type: Object, required: true },
  // 'row'      - horizontal row for embedding inside another card (default)
  // 'card'     - standalone card with border + tint, suitable for a dedicated section
  // 'compact'  - single-line chip with limit only, no progress
  variant: { type: String, default: 'row' },
})

const quotaRef = toRef(props, 'quota')
const meta = computed(() => METRIC_META[props.quota.metric] ?? {})
const sev = computed(() => severity(props.quota))
const styles = computed(() => severityStyles(sev.value))
const { label: countdownLabel } = useLiveCountdown(quotaRef)

const percent = computed(() => {
  const q = props.quota
  if (q.is_unlimited) return 0
  return Math.min(100, q.percent_used ?? 0)
})

const showCountdown = computed(
  () => !props.quota.is_unlimited && !props.quota.is_blocked && props.quota.period !== 'total' && props.quota.period_end,
)

const remainingText = computed(() => {
  const q = props.quota
  if (q.is_unlimited || q.is_blocked) return null
  return q.remaining
})

const periodText = computed(() => formatPeriod(props.quota.period, props.quota.period_count))
const periodFullText = computed(() => formatPeriodFull(props.quota.period, props.quota.period_count))
const resetDate = computed(() => formatResetDate(props.quota.period_end))

const statusMessage = computed(() => {
  const q = props.quota
  if (q.is_blocked) return 'Not in your plan'
  if (q.is_exhausted) {
    return q.period === 'total' ? 'Lifetime cap reached' : `Resets ${resetDate.value ?? 'next period'}`
  }
  if (sev.value === 'critical') return `Only ${q.remaining} left`
  if (sev.value === 'warning') return `Approaching limit`
  return null
})

const valueDisplay = computed(() => {
  const q = props.quota
  if (q.is_unlimited) return null
  if (q.is_blocked) return null
  return { used: q.used, limit: q.limit }
})
</script>

<template>
  <!-- ── Compact: one-row chip for limits in plan cards ──────────────────── -->
  <div v-if="variant === 'compact'" class="flex items-center gap-2 text-xs">
    <component :is="meta.icon" v-if="meta.icon" class="size-3.5 shrink-0" :class="meta.accent" />
    <span class="text-muted-foreground">{{ meta.label }}</span>
    <span
      class="ml-auto font-medium tabular-nums"
      :class="quota.is_blocked ? 'text-muted-foreground/50' : 'text-foreground'"
    >
      <template v-if="quota.is_unlimited">
        <IconInfinity class="inline size-3.5 -mt-0.5" />
        Unlimited
      </template>
      <template v-else-if="quota.is_blocked">—</template>
      <template v-else>
        {{ quota.limit }}
        <span class="text-muted-foreground font-normal"> {{ periodText }}</span>
      </template>
    </span>
  </div>

  <!-- ── Row: integrates into a parent card (subscription card) ──────────── -->
  <div v-else-if="variant === 'row'" class="group flex flex-col gap-2">
    <div class="flex items-center gap-3">
      <component
        :is="meta.icon"
        v-if="meta.icon"
        class="size-4 shrink-0"
        :class="quota.is_blocked ? 'text-muted-foreground/40' : meta.accent"
      />
      <div class="flex-1 min-w-0 flex items-baseline gap-2 flex-wrap">
        <span class="text-sm font-medium tracking-tight">{{ meta.label }}</span>
        <span class="text-[11px] text-muted-foreground/60">{{ periodFullText.toLowerCase() }}</span>
      </div>
      <span class="text-sm tabular-nums shrink-0" :class="styles.text">
        <template v-if="quota.is_unlimited">
          <span class="font-semibold">{{ quota.used }}</span>
          <span class="text-muted-foreground/60 font-normal"> / </span>
          <IconInfinity class="inline size-4 -mt-0.5" />
        </template>
        <template v-else-if="quota.is_blocked">
          <span class="text-muted-foreground/50 text-xs">Not included</span>
        </template>
        <template v-else>
          <span class="font-semibold">{{ valueDisplay.used }}</span>
          <span class="text-muted-foreground/60 font-normal"> / {{ valueDisplay.limit }}</span>
        </template>
      </span>
    </div>
    <Progress
      :model-value="quota.is_unlimited ? 100 : quota.is_blocked ? 0 : percent"
      :class="styles.progress"
      class="h-1 ml-7"
    />
    <div
      class="ml-7 flex flex-wrap items-center justify-between gap-x-3 gap-y-0.5 text-[11px]"
    >
      <span :class="statusMessage ? styles.text : 'text-muted-foreground/50'" class="inline-flex items-center gap-1">
        <IconAlertTriangle v-if="sev === 'warning' || sev === 'critical'" class="size-3" />
        <IconLock v-else-if="sev === 'exhausted' || sev === 'blocked'" class="size-3" />
        <template v-if="statusMessage">{{ statusMessage }}</template>
        <template v-else-if="quota.is_unlimited">No cap</template>
        <template v-else>{{ remainingText }} left</template>
      </span>
      <span v-if="showCountdown" class="text-muted-foreground/60 inline-flex items-center gap-1 tabular-nums">
        <IconClock class="size-2.5" />
        {{ countdownLabel }}
      </span>
      <span v-else-if="quota.period === 'total' && !quota.is_blocked" class="text-muted-foreground/60">Lifetime cap</span>
    </div>
  </div>

  <!-- ── Card: standalone variant (kept for non-billing surfaces) ────────── -->
  <div
    v-else
    class="rounded-xl border border-border bg-card/40 p-4 flex flex-col gap-3 transition-colors"
    :class="[
      sev === 'exhausted' && 'border-destructive/30 bg-destructive/[0.03]',
      sev === 'critical' && 'border-orange-500/25',
      sev === 'warning' && 'border-amber-500/20',
    ]"
  >
    <div class="flex items-start gap-3">
      <div class="size-9 rounded-lg border border-border flex items-center justify-center shrink-0" :class="meta.tint">
        <component :is="meta.icon" v-if="meta.icon" class="size-4.5" :class="meta.accent" />
      </div>
      <div class="flex-1 min-w-0">
        <div class="flex items-center justify-between gap-2">
          <p class="text-sm font-medium leading-tight">{{ meta.label }}</p>
          <span
            class="text-[11px] font-medium tabular-nums px-1.5 py-0.5 rounded border shrink-0"
            :class="styles.chip"
          >
            <template v-if="quota.is_unlimited">
              <IconInfinity class="inline size-3 -mt-0.5" /> Unlimited
            </template>
            <template v-else-if="quota.is_blocked">Not included</template>
            <template v-else>{{ valueDisplay.used }} / {{ valueDisplay.limit }}</template>
          </span>
        </div>
        <p class="text-[11px] text-muted-foreground mt-0.5">{{ periodFullText }}</p>
      </div>
    </div>
    <Progress
      :model-value="quota.is_unlimited ? 100 : quota.is_blocked ? 0 : percent"
      :class="styles.progress"
      class="h-1.5"
    />
    <div class="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 text-[11px] text-muted-foreground">
      <span class="font-medium" :class="styles.text">
        <template v-if="quota.is_unlimited">No cap</template>
        <template v-else-if="quota.is_blocked">Not included</template>
        <template v-else>{{ remainingText }} left</template>
      </span>
      <span v-if="showCountdown" class="inline-flex items-center gap-1">
        <IconClock class="size-3" /> {{ countdownLabel }}
      </span>
    </div>
    <p
      v-if="statusMessage"
      class="text-[11px] leading-snug flex items-start gap-1.5"
      :class="styles.text"
    >
      <IconAlertTriangle v-if="sev !== 'blocked'" class="size-3.5 shrink-0 mt-0.5" />
      <IconLock v-else class="size-3.5 shrink-0 mt-0.5" />
      <span>{{ statusMessage }}</span>
    </p>
  </div>
</template>