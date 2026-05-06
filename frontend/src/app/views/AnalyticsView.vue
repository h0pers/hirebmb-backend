<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import {
  IconTrophy,
  IconCheck,
  IconFlame,
  IconBolt,
  IconLock,
  IconChartBar,
  IconLoader2,
  IconArrowUp,
  IconArrowDown,
  IconClock,
  IconCalendarStats,
} from '@tabler/icons-vue'
import { VisArea, VisAxis, VisLine, VisXYContainer } from '@unovis/vue'
import AppSidebar from '@/components/AppSidebar.vue'
import SiteHeader from '@/components/SiteHeader.vue'
import { SidebarInset, SidebarProvider } from '@/components/ui/sidebar'
import { ScrollArea, ScrollBar } from '@/components/ui/scroll-area'
import { ScrollAreaRoot, ScrollAreaViewport, ScrollAreaCorner } from 'reka-ui'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import {
  ChartContainer,
  ChartCrosshair,
  ChartTooltip,
  ChartTooltipContent,
  componentToString,
} from '@/components/ui/chart'
import { useAnalyticsStore } from '@/app/stores/analytics'

const store = useAnalyticsStore()

const grouping = ref('month')
const comparisonDays = ref(30)

onMounted(() => store.fetchAll('month', 30))

watch(grouping, (val) => store.fetchTimeline(val))
watch(comparisonDays, (val) => store.fetchComparison(val))

// ─── Helpers ──────────────────────────────────────────────────────────────────

function fmtRate(rate) {
  if (rate == null) return '-'
  return (rate * 100).toFixed(1) + '%'
}

function fmtDate(d) {
  if (!d) return '-'
  return new Date(d).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

function fmtDateShort(d) {
  if (!d) return '-'
  return new Date(d).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

function fmtDays(d) {
  if (d == null) return '-'
  return d.toFixed(1) + ' days'
}

function fmtDiff(val) {
  if (val == null) return '-'
  return (val >= 0 ? '+' : '') + val.toFixed(1) + '%'
}

function diffClass(val) {
  if (val == null) return 'text-muted-foreground'
  return val >= 0 ? 'text-emerald-400' : 'text-red-400'
}

function trendBadgeClass(val) {
  if (val == null) return ''
  return val >= 0 ? 'bg-emerald-500/10 text-emerald-400' : 'bg-red-500/10 text-red-400'
}

function fmtTrend(val) {
  if (val == null) return '-'
  return (val >= 0 ? '+' : '') + val.toFixed(1) + '%'
}

// ─── Chart ────────────────────────────────────────────────────────────────────

const chartConfig = {
  created: { label: 'Created', color: 'var(--chart-1)' },
  completed: { label: 'Completed', color: 'var(--chart-2)' },
}

const svgDefs = `
  <linearGradient id="fillCreated" x1="0" y1="0" x2="0" y2="1">
    <stop offset="5%" stop-color="var(--color-created)" stop-opacity="0.8" />
    <stop offset="95%" stop-color="var(--color-created)" stop-opacity="0.1" />
  </linearGradient>
  <linearGradient id="fillCompleted" x1="0" y1="0" x2="0" y2="1">
    <stop offset="5%" stop-color="var(--color-completed)" stop-opacity="0.8" />
    <stop offset="95%" stop-color="var(--color-completed)" stop-opacity="0.1" />
  </linearGradient>
`

const chartData = computed(() => {
  const items = store.timeline?.items ?? []
  return items.map((item) => ({
    period: item.period,
    created: item.created,
    completed: item.completed,
  }))
})

// ─── Status breakdown percentages ─────────────────────────────────────────────

const pctDraft = computed(() => {
  const t = store.overview?.total || 0
  return t > 0 ? (((store.overview?.draft ?? 0) / t) * 100).toFixed(1) : 0
})

const pctInProgress = computed(() => {
  const t = store.overview?.total || 0
  return t > 0 ? (((store.overview?.in_progress ?? 0) / t) * 100).toFixed(1) : 0
})

const pctCompleted = computed(() => {
  const t = store.overview?.total || 0
  return t > 0 ? (((store.overview?.completed ?? 0) / t) * 100).toFixed(1) : 0
})

// ─── Portfolio ────────────────────────────────────────────────────────────────

const portfolioByType = computed(() => (store.portfolio?.by_type ?? []).filter((item) => item.completed > 0))

// ─── Comparison table rows ────────────────────────────────────────────────────

const comparisonRows = computed(() => {
  if (!store.comparison) return []
  return [
    { label: 'Created', curr: store.comparison.current.created, prev: store.comparison.previous.created },
    { label: 'Completed', curr: store.comparison.current.completed, prev: store.comparison.previous.completed },
    {
      label: 'Rate',
      curr: fmtRate(store.comparison.current.completion_rate),
      prev: fmtRate(store.comparison.previous.completion_rate),
    },
    {
      label: 'Avg time',
      curr: fmtDays(store.comparison.current.avg_completion_time_days),
      prev: fmtDays(store.comparison.previous.avg_completion_time_days),
    },
  ]
})
</script>

<template>
  <SidebarProvider>
    <AppSidebar />
    <SidebarInset class="flex h-svh flex-col overflow-hidden">
      <SiteHeader title="Analytics" />

      <!-- Loading -->
      <div v-if="store.loading" class="flex flex-1 items-center justify-center">
        <IconLoader2 class="size-5 animate-spin text-muted-foreground" />
      </div>

      <!-- Empty -->
      <div
        v-else-if="!store.overview && !store.forbidden.overview"
        class="flex flex-1 flex-col items-center justify-center gap-3 p-6 text-center"
      >
        <div class="rounded-full border border-border bg-muted/30 p-4">
          <IconChartBar class="size-7 text-muted-foreground/50" />
        </div>
        <div>
          <p class="text-sm font-medium">No data yet</p>
          <p class="mt-1 text-xs text-muted-foreground">Start logging achievements to see your analytics.</p>
        </div>
      </div>

      <!-- Main -->
      <ScrollArea v-else class="min-h-0 flex-1">
        <div class="flex flex-col gap-4 p-3 sm:gap-5 sm:p-4 md:p-6">
          <!-- ── 1. KPI Overview ─────────────────────────────────────────── -->
          <div class="relative">
            <div
              v-if="store.forbidden.overview"
              class="absolute inset-0 z-10 flex flex-col items-center justify-center gap-2.5 rounded-xl bg-background/70 backdrop-blur-sm"
            >
              <IconLock class="size-4 text-muted-foreground" />
              <p class="text-sm font-medium">Premium feature</p>
              <Button size="sm" as-child>
                <RouterLink to="/billing">Upgrade to unlock</RouterLink>
              </Button>
            </div>

            <div
              :class="store.forbidden.overview ? 'blur-sm pointer-events-none select-none' : ''"
              class="flex flex-col gap-3"
            >
              <!-- KPI grid: 2 cols mobile → 3 cols sm → 6 cols xl -->
              <div class="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-6">
                <div
                  class="overflow-hidden rounded-xl border border-border border-l-[3px] border-l-blue-500 bg-card px-4 py-3.5"
                >
                  <div class="flex items-start justify-between">
                    <p class="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">Total</p>
                    <IconTrophy class="size-3.5 shrink-0 text-blue-400/60" />
                  </div>
                  <div class="mt-2 text-3xl font-bold tracking-tight tabular-nums">
                    {{ store.overview?.total ?? 0 }}
                  </div>
                  <p class="mt-0.5 text-xs text-muted-foreground">All time</p>
                </div>

                <div
                  class="overflow-hidden rounded-xl border border-border border-l-[3px] border-l-emerald-500 bg-card px-4 py-3.5"
                >
                  <div class="flex items-start justify-between">
                    <p class="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">Completed</p>
                    <IconCheck class="size-3.5 shrink-0 text-emerald-400/60" />
                  </div>
                  <div class="mt-2 text-3xl font-bold tracking-tight tabular-nums">
                    {{ store.overview?.completed ?? 0 }}
                  </div>
                  <p class="mt-0.5 text-xs text-muted-foreground">
                    {{ fmtRate(store.overview?.completion_rate) }} rate
                  </p>
                </div>

                <div
                  class="overflow-hidden rounded-xl border border-border border-l-[3px] border-l-orange-500 bg-card px-4 py-3.5"
                >
                  <div class="flex items-start justify-between">
                    <p class="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">Streak</p>
                    <IconFlame class="size-3.5 shrink-0 text-orange-400/60" />
                  </div>
                  <div class="mt-2 text-3xl font-bold tracking-tight tabular-nums">
                    {{ store.overview?.streak_days ?? 0
                    }}<span class="text-base font-normal text-muted-foreground"> days</span>
                  </div>
                  <p class="mt-0.5 text-xs text-muted-foreground">
                    Best {{ store.overview?.max_streak_days ?? 0 }} days
                  </p>
                </div>

                <div
                  class="overflow-hidden rounded-xl border border-border border-l-[3px] border-l-violet-500 bg-card px-4 py-3.5"
                >
                  <div class="flex items-start justify-between">
                    <p class="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">Velocity</p>
                    <IconBolt class="size-3.5 shrink-0 text-violet-400/60" />
                  </div>
                  <div class="mt-2 text-3xl font-bold tracking-tight tabular-nums">
                    {{ store.overview?.completed_last_30_days ?? 0 }}
                  </div>
                  <p class="mt-0.5 text-xs text-muted-foreground">Last 30 days</p>
                </div>

                <div
                  class="overflow-hidden rounded-xl border border-border border-l-[3px] border-l-sky-500 bg-card px-4 py-3.5"
                >
                  <div class="flex items-start justify-between">
                    <p class="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">Avg Time</p>
                    <IconClock class="size-3.5 shrink-0 text-sky-400/60" />
                  </div>
                  <div class="mt-2 text-3xl font-bold tracking-tight tabular-nums">
                    <template v-if="store.overview?.avg_completion_time_days != null">
                      {{ store.overview.avg_completion_time_days.toFixed(1)
                      }}<span class="text-base font-normal text-muted-foreground"> days</span>
                    </template>
                    <template v-else>—</template>
                  </div>
                  <p class="mt-0.5 text-xs text-muted-foreground">
                    median
                    {{
                      store.overview?.median_completion_time_days != null
                        ? store.overview.median_completion_time_days.toFixed(1) + ' days'
                        : '—'
                    }}
                  </p>
                </div>

                <div
                  class="overflow-hidden rounded-xl border border-border border-l-[3px] border-l-pink-500 bg-card px-4 py-3.5"
                >
                  <div class="flex items-start justify-between">
                    <p class="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">Active Days</p>
                    <IconCalendarStats class="size-3.5 shrink-0 text-pink-400/60" />
                  </div>
                  <div class="mt-2 text-3xl font-bold tracking-tight tabular-nums">
                    {{ store.overview?.active_days_count ?? 0 }}
                  </div>
                  <p class="mt-0.5 text-xs text-muted-foreground">With activity</p>
                </div>
              </div>

              <!-- Pipeline strip -->
              <div class="rounded-xl border border-border bg-card px-4 py-4">
                <div class="mb-3 flex items-center justify-between">
                  <span class="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">Pipeline</span>
                  <span class="text-xs text-muted-foreground">{{ store.overview?.total ?? 0 }} total</span>
                </div>
                <div class="flex h-2.5 overflow-hidden rounded-full bg-muted/40">
                  <div class="h-full bg-zinc-400/50 transition-all duration-500" :style="{ width: pctDraft + '%' }" />
                  <div
                    class="h-full bg-blue-400/80 transition-all duration-500"
                    :style="{ width: pctInProgress + '%' }"
                  />
                  <div
                    class="h-full bg-emerald-400 transition-all duration-500"
                    :style="{ width: pctCompleted + '%' }"
                  />
                </div>
                <div class="mt-3 grid grid-cols-3">
                  <div class="flex flex-col gap-1">
                    <div class="flex items-center gap-1.5">
                      <span class="size-2 shrink-0 rounded-full bg-zinc-400/50" />
                      <span class="text-xs text-muted-foreground">Draft</span>
                    </div>
                    <span class="text-sm font-semibold tabular-nums">{{ store.overview?.draft ?? 0 }}</span>
                  </div>
                  <div class="flex flex-col gap-1">
                    <div class="flex items-center gap-1.5">
                      <span class="size-2 shrink-0 rounded-full bg-blue-400/80" />
                      <span class="text-xs text-muted-foreground">In progress</span>
                    </div>
                    <span class="text-sm font-semibold tabular-nums">{{ store.overview?.in_progress ?? 0 }}</span>
                  </div>
                  <div class="flex flex-col gap-1">
                    <div class="flex items-center gap-1.5">
                      <span class="size-2 shrink-0 rounded-full bg-emerald-400" />
                      <span class="text-xs text-muted-foreground">Done</span>
                    </div>
                    <span class="text-sm font-semibold tabular-nums">{{ store.overview?.completed ?? 0 }}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- ── 2. Activity Timeline ────────────────────────────────────── -->
          <div class="relative">
            <div
              v-if="store.forbidden.timeline"
              class="absolute inset-0 z-10 flex flex-col items-center justify-center gap-2.5 rounded-xl bg-background/70 backdrop-blur-sm"
            >
              <IconLock class="size-4 text-muted-foreground" />
              <p class="text-sm font-medium">Premium feature</p>
              <Button size="sm" as-child>
                <RouterLink to="/billing">Upgrade to unlock</RouterLink>
              </Button>
            </div>
            <div :class="store.forbidden.timeline ? 'blur-sm pointer-events-none select-none' : ''">
              <Card class="border-border bg-card">
                <CardHeader class="pb-0">
                  <div class="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                    <div>
                      <CardTitle class="text-base">Activity Timeline</CardTitle>
                      <CardDescription class="mt-0.5">Created vs completed over time</CardDescription>
                    </div>
                    <div class="flex items-center justify-between gap-3 sm:flex-col sm:items-end sm:gap-2">
                      <!-- Grouping buttons -->
                      <div
                        v-if="!store.forbidden.timeline"
                        class="flex overflow-hidden rounded-lg border border-border bg-muted/30"
                      >
                        <button
                          v-for="opt in ['day', 'week', 'month']"
                          :key="opt"
                          class="px-3.5 py-1.5 text-xs font-medium capitalize transition-colors"
                          :class="
                            grouping === opt
                              ? 'bg-primary text-primary-foreground'
                              : 'text-muted-foreground hover:text-foreground'
                          "
                          @click="grouping = opt"
                        >
                          {{ opt }}
                        </button>
                      </div>
                      <div
                        v-else
                        class="flex items-center gap-1.5 rounded-lg border border-border px-3 py-1.5 text-xs text-muted-foreground"
                      >
                        <IconLock class="size-3" />
                        Monthly
                        <span class="rounded bg-primary/10 px-1.5 py-0.5 text-[10px] font-medium text-primary"
                          >Pro</span
                        >
                      </div>
                      <!-- Legend -->
                      <div class="flex items-center gap-3 text-xs text-muted-foreground">
                        <div class="flex items-center gap-1.5">
                          <span class="size-2 rounded-full bg-[var(--chart-1)]" />
                          Created
                        </div>
                        <div class="flex items-center gap-1.5">
                          <span class="size-2 rounded-full bg-[var(--chart-2)]" />
                          Completed
                        </div>
                      </div>
                    </div>
                  </div>
                </CardHeader>
                <CardContent class="px-2 pb-4 pt-4 sm:px-5">
                  <div
                    v-if="!chartData.length"
                    class="flex h-[180px] items-center justify-center text-sm text-muted-foreground sm:h-[240px]"
                  >
                    No timeline data available
                  </div>
                  <ScrollAreaRoot v-else class="relative w-full overflow-hidden">
                    <ScrollAreaViewport class="w-full">
                      <ChartContainer
                        :config="chartConfig"
                        class="aspect-auto h-[180px] min-w-[480px] w-full sm:h-[240px]"
                        :cursor="false"
                      >
                        <VisXYContainer :data="chartData" :svg-defs="svgDefs" :margin="{ left: -40 }">
                          <VisArea :x="(d, i) => i" :y="(d) => d.created" color="url(#fillCreated)" :opacity="0.6" />
                          <VisLine
                            :x="(d, i) => i"
                            :y="(d) => d.created"
                            :color="chartConfig.created.color"
                            :line-width="1.5"
                          />
                          <VisArea
                            :x="(d, i) => i"
                            :y="(d) => d.completed"
                            color="url(#fillCompleted)"
                            :opacity="0.6"
                          />
                          <VisLine
                            :x="(d, i) => i"
                            :y="(d) => d.completed"
                            :color="chartConfig.completed.color"
                            :line-width="1.5"
                          />
                          <VisAxis
                            type="x"
                            :x="(d, i) => i"
                            :tick-line="false"
                            :domain-line="false"
                            :grid-line="false"
                            :num-ticks="4"
                            :tick-format="(i) => chartData[Math.round(i)]?.period ?? ''"
                          />
                          <VisAxis type="y" :num-ticks="3" :tick-line="false" :domain-line="false" />
                          <ChartTooltip />
                          <ChartCrosshair
                            :template="
                              componentToString(chartConfig, ChartTooltipContent, {
                                labelFormatter: (i) => chartData[Math.round(i)]?.period ?? '',
                              })
                            "
                            :color="() => chartConfig.created.color"
                          />
                        </VisXYContainer>
                      </ChartContainer>
                    </ScrollAreaViewport>
                    <ScrollBar orientation="horizontal" />
                    <ScrollAreaCorner />
                  </ScrollAreaRoot>
                </CardContent>
              </Card>
            </div>
          </div>

          <!-- ── 3. Portfolio Readiness ──────────────────────────────────── -->
          <div class="relative">
            <div :class="store.forbidden.portfolio ? 'blur-sm pointer-events-none select-none' : ''">
              <Card class="border-border bg-card">
                <CardHeader class="pb-4">
                  <CardTitle class="text-base">Portfolio Readiness</CardTitle>
                  <CardDescription class="mt-0.5">Evidence-backed, documentation-complete achievements</CardDescription>
                </CardHeader>
                <CardContent class="pt-0">
                  <div
                    v-if="!store.portfolio || store.portfolio.total_completed === 0"
                    class="py-10 text-center text-sm text-muted-foreground"
                  >
                    Complete achievements and add proofs to see your score.
                  </div>
                  <div v-else class="flex flex-col gap-5 md:grid md:grid-cols-3 md:gap-6">
                    <!-- Score + Funnel: side by side on mobile -->
                    <div class="grid grid-cols-2 gap-4 md:col-span-2 md:grid-cols-1 lg:grid-cols-2">
                      <!-- Score -->
                      <div class="flex flex-col gap-3">
                        <div class="flex items-baseline gap-2">
                          <span class="text-4xl font-bold tracking-tight tabular-nums">
                            {{ (store.portfolio.portfolio_ready_share * 100).toFixed(0) }}%
                          </span>
                          <span class="text-xs text-muted-foreground">ready</span>
                        </div>
                        <div class="h-2 overflow-hidden rounded-full bg-muted/40">
                          <div
                            class="h-full rounded-full bg-gradient-to-r from-emerald-500 to-emerald-400 transition-all duration-700"
                            :style="{ width: (store.portfolio.portfolio_ready_share * 100).toFixed(1) + '%' }"
                          />
                        </div>
                        <div class="space-y-1.5">
                          <div class="flex items-center justify-between">
                            <span class="text-xs text-muted-foreground">Full docs</span>
                            <span class="text-xs font-medium">
                              {{ store.portfolio.portfolio_ready_count }} / {{ store.portfolio.total_completed }}
                            </span>
                          </div>
                          <div class="flex items-center justify-between">
                            <span class="text-xs text-muted-foreground">Any evidence</span>
                            <span class="text-xs font-medium">{{
                              fmtRate(store.portfolio.funnel?.proof_coverage_rate)
                            }}</span>
                          </div>
                        </div>
                      </div>

                      <!-- Funnel -->
                      <div class="flex flex-col gap-1.5">
                        <div
                          class="flex items-center justify-between rounded-lg border border-border bg-muted/20 px-3 py-2.5"
                        >
                          <span class="text-xs text-muted-foreground">Completed</span>
                          <span class="text-sm font-bold tabular-nums">{{
                            store.portfolio.funnel.completed_total
                          }}</span>
                        </div>
                        <div class="mx-auto h-4 w-px bg-border/60" />
                        <div
                          class="flex items-center justify-between rounded-lg border border-border bg-muted/20 px-3 py-2.5"
                        >
                          <span class="text-xs text-muted-foreground">With proof</span>
                          <div class="flex items-center gap-2">
                            <span class="text-xs text-muted-foreground">{{
                              fmtRate(store.portfolio.funnel.proof_coverage_rate)
                            }}</span>
                            <span class="text-sm font-bold tabular-nums">{{
                              store.portfolio.funnel.with_any_proof
                            }}</span>
                          </div>
                        </div>
                        <div class="mx-auto h-4 w-px bg-border/60" />
                        <div
                          class="flex items-center justify-between rounded-lg border border-emerald-500/30 bg-emerald-500/5 px-3 py-2.5"
                        >
                          <span class="text-xs text-muted-foreground">Portfolio ready</span>
                          <div class="flex items-center gap-2">
                            <span class="text-xs text-emerald-400">{{
                              fmtRate(store.portfolio.funnel.ready_from_proof_rate)
                            }}</span>
                            <span class="text-sm font-bold tabular-nums text-emerald-400">{{
                              store.portfolio.funnel.portfolio_ready
                            }}</span>
                          </div>
                        </div>
                      </div>
                    </div>

                    <!-- By Type -->
                    <div class="border-t border-border pt-4 md:border-l md:border-t-0 md:pl-6 md:pt-0">
                      <p class="mb-3 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                        By Type
                      </p>
                      <div v-if="!portfolioByType.length" class="py-4 text-center text-sm text-muted-foreground">
                        No data yet.
                      </div>
                      <div v-else class="space-y-3">
                        <div v-for="item in portfolioByType" :key="item.type" class="flex items-center gap-3">
                          <div class="min-w-0 flex-1">
                            <div class="flex items-center justify-between gap-2 text-xs">
                              <span class="truncate font-medium">{{ item.label }}</span>
                              <span
                                class="shrink-0 font-medium tabular-nums"
                                :class="item.portfolio_ready_share > 0 ? 'text-emerald-400' : 'text-muted-foreground'"
                              >
                                {{ fmtRate(item.portfolio_ready_share) }}
                              </span>
                            </div>
                            <div class="mt-1.5 h-1 overflow-hidden rounded-full bg-muted/40">
                              <div
                                class="h-full rounded-full bg-emerald-400/60 transition-all"
                                :style="{ width: fmtRate(item.portfolio_ready_share) }"
                              />
                            </div>
                          </div>
                          <span class="shrink-0 text-xs tabular-nums text-muted-foreground">
                            {{ item.portfolio_ready }}/{{ item.completed }}
                          </span>
                        </div>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
            <div
              v-if="store.forbidden.portfolio"
              class="absolute inset-0 flex flex-col items-center justify-center gap-2.5 rounded-xl bg-background/70 backdrop-blur-sm"
            >
              <IconLock class="size-4 text-muted-foreground" />
              <p class="text-sm font-medium">Premium feature</p>
              <Button size="sm" as-child>
                <RouterLink to="/billing">Upgrade to unlock</RouterLink>
              </Button>
            </div>
          </div>

          <!-- ── 4. Period Comparison + Skills ──────────────────────────── -->
          <div class="grid grid-cols-1 gap-4 md:grid-cols-2 sm:gap-5">
            <!-- Period Comparison -->
            <div class="relative">
              <div :class="store.forbidden.comparison ? 'blur-sm pointer-events-none select-none' : ''">
                <Card class="border-border bg-card">
                  <CardHeader class="pb-4">
                    <div class="flex items-start justify-between gap-3">
                      <div>
                        <CardTitle class="text-base">Period Comparison</CardTitle>
                        <CardDescription class="mt-0.5">Current vs previous period</CardDescription>
                      </div>
                      <div class="flex overflow-hidden rounded-lg border border-border bg-muted/30">
                        <button
                          v-for="opt in [7, 30, 90]"
                          :key="opt"
                          class="px-3.5 py-1.5 text-xs font-medium transition-colors"
                          :class="
                            comparisonDays === opt
                              ? 'bg-primary text-primary-foreground'
                              : 'text-muted-foreground hover:text-foreground'
                          "
                          @click="comparisonDays = opt"
                        >
                          {{ opt }} days
                        </button>
                      </div>
                    </div>
                  </CardHeader>
                  <CardContent class="p-0">
                    <div v-if="!store.comparison" class="px-5 py-10 text-center text-sm text-muted-foreground">
                      No comparison data available
                    </div>
                    <div v-else>
                      <table class="w-full text-sm">
                        <thead>
                          <tr class="border-b border-border">
                            <th class="px-5 py-2.5 text-left text-xs text-muted-foreground"></th>
                            <th class="px-4 py-2.5 text-right text-xs">
                              <div class="font-semibold">Current</div>
                              <div class="mt-0.5 text-[10px] font-normal text-muted-foreground/60">
                                {{ fmtDateShort(store.comparison.current.start_date) }} -
                                {{ fmtDateShort(store.comparison.current.end_date) }}
                              </div>
                            </th>
                            <th class="px-4 py-2.5 text-right text-xs font-medium text-muted-foreground">
                              <div>Previous</div>
                              <div class="mt-0.5 text-[10px] font-normal text-muted-foreground/60">
                                {{ fmtDateShort(store.comparison.previous.start_date) }} -
                                {{ fmtDateShort(store.comparison.previous.end_date) }}
                              </div>
                            </th>
                          </tr>
                        </thead>
                        <tbody>
                          <tr
                            v-for="(row, i) in comparisonRows"
                            :key="row.label"
                            :class="i < comparisonRows.length - 1 ? 'border-b border-border/40' : ''"
                          >
                            <td class="px-5 py-2.5 text-xs text-muted-foreground">{{ row.label }}</td>
                            <td class="px-4 py-2.5 text-right text-sm font-semibold tabular-nums">{{ row.curr }}</td>
                            <td class="px-4 py-2.5 text-right text-sm tabular-nums text-muted-foreground">
                              {{ row.prev }}
                            </td>
                          </tr>
                        </tbody>
                      </table>
                      <!-- Diff tiles -->
                      <div class="grid grid-cols-2 gap-3 border-t border-border p-4">
                        <div class="flex flex-col gap-1 rounded-lg bg-muted/30 px-3 py-3">
                          <p class="text-xs text-muted-foreground">Completed</p>
                          <div
                            class="mt-0.5 flex items-center gap-1 text-sm font-bold"
                            :class="diffClass(store.comparison.completed_diff_percent)"
                          >
                            <IconArrowUp v-if="store.comparison.completed_diff_percent >= 0" class="size-3.5" />
                            <IconArrowDown v-else class="size-3.5" />
                            {{ fmtDiff(store.comparison.completed_diff_percent) }}
                          </div>
                          <p class="mt-0.5 text-[11px] text-muted-foreground">
                            {{ store.comparison.completed_diff >= 0 ? '+' : ''
                            }}{{ store.comparison.completed_diff }} absolute
                          </p>
                        </div>
                        <div class="flex flex-col gap-1 rounded-lg bg-muted/30 px-3 py-3">
                          <p class="text-xs text-muted-foreground">Completion rate</p>
                          <div
                            class="mt-0.5 flex items-center gap-1 text-sm font-bold"
                            :class="diffClass(store.comparison.completion_rate_diff)"
                          >
                            <IconArrowUp v-if="store.comparison.completion_rate_diff >= 0" class="size-3.5" />
                            <IconArrowDown v-else class="size-3.5" />
                            {{ fmtDiff(store.comparison.completion_rate_diff * 100) }}
                          </div>
                          <p class="mt-0.5 text-[11px] text-muted-foreground">vs previous</p>
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </div>
              <div
                v-if="store.forbidden.comparison"
                class="absolute inset-0 flex flex-col items-center justify-center gap-2.5 rounded-xl bg-background/70 backdrop-blur-sm"
              >
                <IconLock class="size-4 text-muted-foreground" />
                <p class="text-sm font-medium">Premium feature</p>
                <Button size="sm" as-child>
                  <RouterLink to="/billing">Upgrade to unlock</RouterLink>
                </Button>
              </div>
            </div>

            <!-- Top Skills & Tags -->
            <div class="relative">
              <div
                v-if="store.forbidden.skills"
                class="absolute inset-0 z-10 flex flex-col items-center justify-center gap-2.5 rounded-xl bg-background/70 backdrop-blur-sm"
              >
                <IconLock class="size-4 text-muted-foreground" />
                <p class="text-sm font-medium">Premium feature</p>
                <Button size="sm" as-child>
                  <RouterLink to="/billing">Upgrade to unlock</RouterLink>
                </Button>
              </div>
              <div :class="store.forbidden.skills ? 'blur-sm pointer-events-none select-none' : ''">
                <Card class="border-border bg-card">
                  <CardHeader class="pb-4">
                    <CardTitle class="text-base">Top Skills &amp; Tags</CardTitle>
                    <CardDescription class="mt-0.5">Sorted by completed achievements</CardDescription>
                  </CardHeader>
                  <CardContent class="p-0">
                    <div
                      v-if="!store.skills || !store.skills.length"
                      class="px-5 py-10 text-center text-sm text-muted-foreground"
                    >
                      No skills data available
                    </div>
                    <div v-else>
                      <!-- Mobile list (hidden sm+) -->
                      <div class="flex flex-col sm:hidden">
                        <template v-for="(skill, index) in store.skills" :key="skill.name + '-m'">
                          <div
                            v-if="!store.forbidden.skills || index < 3"
                            class="flex items-center gap-3 border-b border-border/40 px-4 py-3 last:border-0"
                          >
                            <span class="w-5 shrink-0 text-center text-xs text-muted-foreground/40">{{
                              index + 1
                            }}</span>
                            <div class="min-w-0 flex-1">
                              <div class="flex items-center justify-between gap-2">
                                <span class="truncate text-sm font-medium">{{ skill.name }}</span>
                                <div class="flex shrink-0 items-center gap-2">
                                  <span class="text-xs tabular-nums text-muted-foreground"
                                    >{{ skill.completed }}/{{ skill.total }}</span
                                  >
                                  <span
                                    v-if="skill.trend_7d != null"
                                    class="inline-flex items-center rounded px-1.5 py-0.5 text-xs font-medium"
                                    :class="trendBadgeClass(skill.trend_7d)"
                                  >
                                    {{ fmtTrend(skill.trend_7d) }}
                                  </span>
                                </div>
                              </div>
                              <div class="mt-2 flex items-center gap-2">
                                <div class="h-1 flex-1 overflow-hidden rounded-full bg-muted/40">
                                  <div
                                    class="h-full rounded-full bg-primary/60 transition-all"
                                    :style="{ width: fmtRate(skill.completion_rate) }"
                                  />
                                </div>
                                <span class="w-10 shrink-0 text-right text-xs tabular-nums text-muted-foreground">
                                  {{ fmtRate(skill.completion_rate) }}
                                </span>
                              </div>
                            </div>
                          </div>
                        </template>
                      </div>

                      <!-- Desktop table (sm+) -->
                      <ScrollArea class="hidden h-72 sm:block">
                        <table class="w-full text-sm">
                          <thead class="sticky top-0 bg-card">
                            <tr class="border-b border-border">
                              <th class="px-5 pb-2 pt-1 text-center text-xs font-medium text-muted-foreground">#</th>
                              <th class="pb-2 pt-1 text-left text-xs font-medium text-muted-foreground">Tag</th>
                              <th class="pb-2 pt-1 text-right text-xs font-medium text-muted-foreground">Done</th>
                              <th
                                class="hidden pb-2 pt-1 text-right text-xs font-medium text-muted-foreground md:table-cell"
                              >
                                Total
                              </th>
                              <th class="pb-2 pt-1 pr-5 text-right text-xs font-medium text-muted-foreground">Rate</th>
                              <th
                                class="hidden pb-2 pt-1 text-right text-xs font-medium text-muted-foreground lg:table-cell"
                              >
                                Avg time
                              </th>
                              <th class="pb-2 pt-1 pr-5 text-right text-xs font-medium text-muted-foreground">
                                7 days
                              </th>
                              <th
                                class="hidden pb-2 pt-1 pr-5 text-right text-xs font-medium text-muted-foreground md:table-cell"
                              >
                                30 days
                              </th>
                            </tr>
                          </thead>
                          <tbody>
                            <template v-for="(skill, index) in store.skills" :key="skill.name">
                              <tr
                                v-if="!store.forbidden.skills || index < 3"
                                class="border-b border-border/40 transition-colors last:border-0 hover:bg-muted/20"
                              >
                                <td class="px-5 py-2.5 text-center text-xs text-muted-foreground/40">
                                  {{ index + 1 }}
                                </td>
                                <td class="py-2.5 pr-3 font-medium">{{ skill.name }}</td>
                                <td class="py-2.5 text-right tabular-nums font-medium">{{ skill.completed }}</td>
                                <td class="hidden py-2.5 text-right tabular-nums text-muted-foreground md:table-cell">
                                  {{ skill.total }}
                                </td>
                                <td class="py-2.5 pr-5">
                                  <div class="flex flex-col items-end gap-1">
                                    <span class="text-xs tabular-nums text-muted-foreground">{{
                                      fmtRate(skill.completion_rate)
                                    }}</span>
                                    <div class="h-1 w-16 overflow-hidden rounded-full bg-muted/40">
                                      <div
                                        class="h-full rounded-full bg-primary/60 transition-all"
                                        :style="{ width: fmtRate(skill.completion_rate) }"
                                      />
                                    </div>
                                  </div>
                                </td>
                                <td
                                  class="hidden py-2.5 text-right tabular-nums text-xs text-muted-foreground lg:table-cell"
                                >
                                  {{ fmtDays(skill.avg_completion_time_days) }}
                                </td>
                                <td class="py-2.5 pr-5 text-right">
                                  <span
                                    v-if="skill.trend_7d != null"
                                    class="inline-flex items-center rounded px-1.5 py-0.5 text-xs font-medium"
                                    :class="trendBadgeClass(skill.trend_7d)"
                                  >
                                    {{ fmtTrend(skill.trend_7d) }}
                                  </span>
                                  <span v-else class="text-xs text-muted-foreground">-</span>
                                </td>
                                <td class="hidden py-2.5 pr-5 text-right md:table-cell">
                                  <span
                                    v-if="skill.trend_30d != null"
                                    class="inline-flex items-center rounded px-1.5 py-0.5 text-xs font-medium"
                                    :class="trendBadgeClass(skill.trend_30d)"
                                  >
                                    {{ fmtTrend(skill.trend_30d) }}
                                  </span>
                                  <span v-else class="text-xs text-muted-foreground">-</span>
                                </td>
                              </tr>
                            </template>
                          </tbody>
                        </table>
                      </ScrollArea>
                    </div>

                    <!-- Upgrade CTA for free users with more skills -->
                    <template v-if="store.forbidden.skills && store.skills && store.skills.length > 3">
                      <div class="pointer-events-none relative -mt-12 h-16 bg-gradient-to-t from-card to-transparent" />
                      <div class="flex justify-center pb-4">
                        <Button size="sm" variant="outline" as-child>
                          <RouterLink to="/billing">Unlock all {{ store.skills.length }} skills</RouterLink>
                        </Button>
                      </div>
                    </template>
                    <div v-else class="pb-1" />
                  </CardContent>
                </Card>
              </div>
            </div>
          </div>
          <!-- end bottom grid -->
        </div>
      </ScrollArea>
    </SidebarInset>
  </SidebarProvider>
</template>
