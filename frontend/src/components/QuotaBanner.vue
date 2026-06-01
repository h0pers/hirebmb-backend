<script setup>
import { computed, toRef } from 'vue'
import { RouterLink } from 'vue-router'
import { IconArrowRight, IconClock } from '@tabler/icons-vue'
import {
  METRIC_META,
  formatResetDate,
  severity,
  useLiveCountdown,
} from '@/app/lib/quota'

const props = defineProps({
  quota: { type: Object, required: true },
  threshold: { type: String, default: 'warning' },
  upgradePath: { type: String, default: '/billing' },
})

const quotaRef = toRef(props, 'quota')
const meta = computed(() => METRIC_META[props.quota.metric] ?? {})
const sev = computed(() => severity(props.quota))
const { label: countdownLabel } = useLiveCountdown(quotaRef)

const THRESHOLDS = { unlimited: -1, ok: 0, warning: 1, critical: 2, exhausted: 3, blocked: 3 }

const visible = computed(() => {
  const q = props.quota
  if (!q || q.is_unlimited) return false
  return THRESHOLDS[sev.value] >= THRESHOLDS[props.threshold]
})

const textColor = computed(() => {
  if (sev.value === 'exhausted' || sev.value === 'blocked') return 'text-destructive'
  if (sev.value === 'critical') return 'text-orange-400'
  return 'text-amber-400'
})

const containerClasses = computed(() => {
  if (sev.value === 'exhausted' || sev.value === 'blocked') return 'border-destructive/30 bg-destructive/[0.04]'
  if (sev.value === 'critical') return 'border-orange-500/30 bg-orange-500/[0.04]'
  return 'border-amber-500/30 bg-amber-500/[0.04]'
})

const headline = computed(() => {
  const q = props.quota
  const label = (meta.value.short ?? q.metric_label ?? 'Quota').toLowerCase()
  if (q.is_blocked) return `${meta.value.label ?? 'This feature'} is not included in your plan`
  if (q.is_exhausted) return `You've used all your ${label}`
  if (sev.value === 'critical') return `Only ${q.remaining} ${label} left`
  return `Running low on ${label}`
})

const resetText = computed(() => {
  const q = props.quota
  if (q.is_unlimited || q.period === 'total' || !q.period_end) return null
  return `${countdownLabel.value} until reset · ${formatResetDate(q.period_end)}`
})
</script>

<template>
  <div
    v-if="visible"
    role="alert"
    :class="[
      'w-full rounded-lg border px-4 py-3 flex items-center gap-3',
      containerClasses,
    ]"
  >
    <component :is="meta.icon" v-if="meta.icon" class="size-4 shrink-0" :class="textColor" />
    <div class="flex-1 min-w-0 flex flex-col gap-0.5">
      <p class="text-sm font-medium leading-tight" :class="textColor">{{ headline }}</p>
      <p class="text-xs text-muted-foreground leading-snug">
        <template v-if="quota.is_blocked">Upgrade your plan to unlock this feature.</template>
        <template v-else-if="quota.is_exhausted && quota.period === 'total'">
          You've reached the lifetime cap of {{ quota.limit }}. Upgrade for more.
        </template>
        <template v-else-if="quota.is_exhausted">
          Your limit of {{ quota.limit }} resets next period. Upgrade for more headroom.
        </template>
        <template v-else>
          Using <span class="tabular-nums font-medium text-foreground">{{ quota.used }}</span> of
          <span class="tabular-nums font-medium text-foreground">{{ quota.limit }}</span>.
          <span v-if="resetText" class="inline-flex items-center gap-1 ml-1">
            <IconClock class="size-3" />{{ resetText }}
          </span>
        </template>
      </p>
    </div>
    <RouterLink
      :to="upgradePath"
      class="ml-auto shrink-0 inline-flex items-center gap-1 text-xs font-medium hover:underline underline-offset-2"
      :class="textColor"
    >
      Upgrade
      <IconArrowRight class="size-3" />
    </RouterLink>
  </div>
</template>