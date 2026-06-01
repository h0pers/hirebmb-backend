import { computed, onUnmounted, ref } from 'vue'
import {
  IconTrophy,
  IconBriefcase,
  IconFileText,
  IconSparkles,
  IconUpload,
} from '@tabler/icons-vue'

export const Metric = Object.freeze({
  ACHIEVEMENTS: 'tracker.achievements',
  CAREER_EVENTS: 'tracker.career_events',
  REPORTS: 'tracker.reports',
  AI_GENERATIONS: 'ai.generations',
  CV_IMPORTS: 'tracker.cv_imports',
})

export const METRIC_META = Object.freeze({
  [Metric.ACHIEVEMENTS]: {
    label: 'Achievements',
    short: 'achievements',
    icon: IconTrophy,
    accent: 'text-emerald-400',
    tint: 'bg-emerald-500/10 border-emerald-500/20',
  },
  [Metric.CAREER_EVENTS]: {
    label: 'Career positions',
    short: 'positions',
    icon: IconBriefcase,
    accent: 'text-blue-400',
    tint: 'bg-blue-500/10 border-blue-500/20',
  },
  [Metric.REPORTS]: {
    label: 'Reports',
    short: 'reports',
    icon: IconFileText,
    accent: 'text-violet-400',
    tint: 'bg-violet-500/10 border-violet-500/20',
  },
  [Metric.AI_GENERATIONS]: {
    label: 'AI generations',
    short: 'AI messages',
    icon: IconSparkles,
    accent: 'text-yellow-400',
    tint: 'bg-yellow-500/10 border-yellow-500/20',
  },
  [Metric.CV_IMPORTS]: {
    label: 'CV imports',
    short: 'CV imports',
    icon: IconUpload,
    accent: 'text-orange-400',
    tint: 'bg-orange-500/10 border-orange-500/20',
  },
})

const PERIOD_SHORT = {
  hour: 'hr',
  day: 'day',
  week: 'wk',
  month: 'mo',
  year: 'yr',
  total: 'total',
}

export function formatPeriod(period, count = 1) {
  if (period === 'total') return 'lifetime'
  const short = PERIOD_SHORT[period] ?? period
  if (count === 1) return `per ${short}`
  return `per ${count} ${short}s`
}

export function formatPeriodFull(period, count = 1) {
  if (period === 'total') return 'Lifetime'
  if (count === 1) return `Per ${period}`
  return `Every ${count} ${period}s`
}

export function formatCountdown(seconds) {
  if (seconds == null) return null
  if (seconds <= 0) return 'Resets soon'
  const d = Math.floor(seconds / 86400)
  const h = Math.floor((seconds % 86400) / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  const s = seconds % 60
  if (d >= 1) return h > 0 ? `${d}d ${h}h` : `${d}d`
  if (h >= 1) return m > 0 ? `${h}h ${m}m` : `${h}h`
  if (m >= 1) return s > 0 && m < 5 ? `${m}m ${s}s` : `${m}m`
  return `${s}s`
}

export function formatResetDate(isoString) {
  if (!isoString) return null
  const d = new Date(isoString)
  return d.toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  })
}

export function severity(quota) {
  if (!quota) return 'ok'
  if (quota.is_unlimited) return 'unlimited'
  if (quota.is_blocked) return 'blocked'
  if (quota.is_exhausted) return 'exhausted'
  const pct = quota.percent_used ?? 0
  if (pct >= 90) return 'critical'
  if (pct >= 75) return 'warning'
  return 'ok'
}

const SEVERITY_STYLES = Object.freeze({
  ok: {
    progress: 'bg-emerald-500/20 [&_[data-slot=progress-indicator]]:bg-emerald-400',
    text: 'text-emerald-400',
    chip: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
  },
  warning: {
    progress: 'bg-amber-500/15 [&_[data-slot=progress-indicator]]:bg-amber-400',
    text: 'text-amber-400',
    chip: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
  },
  critical: {
    progress: 'bg-orange-500/15 [&_[data-slot=progress-indicator]]:bg-orange-400',
    text: 'text-orange-400',
    chip: 'bg-orange-500/10 text-orange-400 border-orange-500/20',
  },
  exhausted: {
    progress: 'bg-destructive/15 [&_[data-slot=progress-indicator]]:bg-destructive',
    text: 'text-destructive',
    chip: 'bg-destructive/10 text-destructive border-destructive/20',
  },
  blocked: {
    progress: 'bg-zinc-500/15 [&_[data-slot=progress-indicator]]:bg-zinc-500',
    text: 'text-muted-foreground',
    chip: 'bg-zinc-500/10 text-muted-foreground border-zinc-500/20',
  },
  unlimited: {
    progress: 'bg-emerald-500/15 [&_[data-slot=progress-indicator]]:bg-emerald-400/70',
    text: 'text-emerald-400',
    chip: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
  },
})

export function severityStyles(sev) {
  return SEVERITY_STYLES[sev] ?? SEVERITY_STYLES.ok
}

export function useLiveCountdown(quotaRef) {
  const now = ref(Date.now())
  let timer = null

  function tick() {
    now.value = Date.now()
  }

  function start() {
    if (timer) return
    timer = setInterval(tick, 1000)
  }

  function stop() {
    if (timer) {
      clearInterval(timer)
      timer = null
    }
  }

  start()
  onUnmounted(stop)

  const secondsRemaining = computed(() => {
    const q = quotaRef.value
    if (!q || q.is_unlimited || q.period === 'total' || !q.period_end) return null
    const end = new Date(q.period_end).getTime()
    const diff = Math.max(0, Math.floor((end - now.value) / 1000))
    return diff
  })

  const label = computed(() => formatCountdown(secondsRemaining.value))

  return { secondsRemaining, label }
}