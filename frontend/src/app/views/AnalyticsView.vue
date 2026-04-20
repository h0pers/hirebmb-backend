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
import { ScrollArea } from '@/components/ui/scroll-area'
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

function fmtDays(d) {
  if (d == null) return '-'
  return d.toFixed(1) + 'd'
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
</script>

<template>
  <SidebarProvider>
    <AppSidebar />
    <SidebarInset class="flex flex-col h-svh overflow-hidden">
      <SiteHeader title="Analytics" />

      <!-- Loading state -->
      <div v-if="store.loading" class="flex flex-1 items-center justify-center py-24">
        <IconLoader2 class="size-8 animate-spin text-muted-foreground" />
      </div>

      <!-- Empty state -->
      <div
        v-else-if="!store.overview && !store.forbidden.overview"
        class="flex flex-1 flex-col items-center justify-center py-24 gap-3"
      >
        <IconChartBar class="size-10 text-muted-foreground/40" />
        <p class="text-sm text-muted-foreground">No data yet - start logging achievements.</p>
      </div>

      <!-- Main content -->
      <ScrollArea v-else class="flex-1 min-h-0">
        <div class="flex flex-col gap-6 p-4 md:p-6">
          <!-- Row 1: Stat cards (6) + Status strip -->
          <div class="relative flex flex-col gap-4">
            <div
              v-if="store.forbidden.overview"
              class="absolute inset-0 z-10 flex flex-col items-center justify-center gap-3 rounded-xl bg-background/60 backdrop-blur-sm"
            >
              <div class="flex items-center gap-2 text-sm font-medium text-muted-foreground">
                <IconLock class="size-4" />
                Premium feature
              </div>
              <Button size="sm" as-child>
                <RouterLink to="/billing">Upgrade to unlock</RouterLink>
              </Button>
            </div>
            <div
              :class="store.forbidden.overview ? 'blur-sm pointer-events-none select-none' : ''"
              class="flex flex-col gap-4"
            >
              <div class="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-6">
                <!-- Total -->
                <Card class="relative overflow-hidden border-border bg-card hover:border-white/20 transition-colors">
                  <div class="absolute -left-4 -top-4 size-20 rounded-full bg-blue-500/10 blur-xl" />
                  <CardHeader class="flex flex-row items-start justify-between pb-2">
                    <CardTitle class="text-sm font-medium text-muted-foreground"> Total Achievements </CardTitle>
                    <IconTrophy class="size-4 text-blue-400 shrink-0" />
                  </CardHeader>
                  <CardContent>
                    <div class="text-3xl font-bold tracking-tight">
                      {{ store.overview?.total ?? 0 }}
                    </div>
                    <p class="mt-1 text-xs text-muted-foreground">All time</p>
                  </CardContent>
                </Card>

                <!-- Completed -->
                <Card class="relative overflow-hidden border-border bg-card hover:border-white/20 transition-colors">
                  <div class="absolute -left-4 -top-4 size-20 rounded-full bg-emerald-500/10 blur-xl" />
                  <CardHeader class="flex flex-row items-start justify-between pb-2">
                    <CardTitle class="text-sm font-medium text-muted-foreground">Completed</CardTitle>
                    <IconCheck class="size-4 text-emerald-400 shrink-0" />
                  </CardHeader>
                  <CardContent>
                    <div class="text-3xl font-bold tracking-tight">
                      {{ store.overview?.completed ?? 0 }}
                    </div>
                    <p class="mt-1 text-xs text-muted-foreground">
                      {{ fmtRate(store.overview?.completion_rate) }} completion rate
                    </p>
                  </CardContent>
                </Card>

                <!-- Streak -->
                <Card class="relative overflow-hidden border-border bg-card hover:border-white/20 transition-colors">
                  <div class="absolute -left-4 -top-4 size-20 rounded-full bg-orange-500/10 blur-xl" />
                  <CardHeader class="flex flex-row items-start justify-between pb-2">
                    <CardTitle class="text-sm font-medium text-muted-foreground"> Current Streak </CardTitle>
                    <IconFlame class="size-4 text-orange-400 shrink-0" />
                  </CardHeader>
                  <CardContent>
                    <div class="text-3xl font-bold tracking-tight">
                      {{ store.overview?.streak_days ?? 0 }}
                      <span class="text-base font-normal text-muted-foreground">days</span>
                    </div>
                    <p class="mt-1 text-xs text-muted-foreground">
                      Best: {{ store.overview?.max_streak_days ?? 0 }} days
                    </p>
                  </CardContent>
                </Card>

                <!-- Velocity -->
                <Card class="relative overflow-hidden border-border bg-card hover:border-white/20 transition-colors">
                  <div class="absolute -left-4 -top-4 size-20 rounded-full bg-purple-500/10 blur-xl" />
                  <CardHeader class="flex flex-row items-start justify-between pb-2">
                    <CardTitle class="text-sm font-medium text-muted-foreground">Velocity</CardTitle>
                    <IconBolt class="size-4 text-purple-400 shrink-0" />
                  </CardHeader>
                  <CardContent>
                    <div class="text-3xl font-bold tracking-tight">
                      {{ store.overview?.completed_last_30_days ?? 0 }}
                    </div>
                    <p class="mt-1 text-xs text-muted-foreground">Completed last 30 days</p>
                  </CardContent>
                </Card>

                <!-- Avg Completion Time -->
                <Card class="relative overflow-hidden border-border bg-card hover:border-white/20 transition-colors">
                  <div class="absolute -left-4 -top-4 size-20 rounded-full bg-sky-500/10 blur-xl" />
                  <CardHeader class="flex flex-row items-start justify-between pb-2">
                    <CardTitle class="text-sm font-medium text-muted-foreground"> Avg Completion Time </CardTitle>
                    <IconClock class="size-4 text-sky-400 shrink-0" />
                  </CardHeader>
                  <CardContent>
                    <div class="text-3xl font-bold tracking-tight">
                      {{
                        store.overview?.avg_completion_time_days != null
                          ? store.overview?.avg_completion_time_days.toFixed(1) + 'd'
                          : '\u2014'
                      }}
                    </div>
                    <p class="mt-1 text-xs text-muted-foreground">
                      median:
                      {{
                        store.overview?.median_completion_time_days != null
                          ? store.overview?.median_completion_time_days.toFixed(1) + 'd'
                          : '\u2014'
                      }}
                    </p>
                  </CardContent>
                </Card>

                <!-- Active Days -->
                <Card class="relative overflow-hidden border-border bg-card hover:border-white/20 transition-colors">
                  <div class="absolute -left-4 -top-4 size-20 rounded-full bg-pink-500/10 blur-xl" />
                  <CardHeader class="flex flex-row items-start justify-between pb-2">
                    <CardTitle class="text-sm font-medium text-muted-foreground">Active Days</CardTitle>
                    <IconCalendarStats class="size-4 text-pink-400 shrink-0" />
                  </CardHeader>
                  <CardContent>
                    <div class="text-3xl font-bold tracking-tight">
                      {{ store.overview?.active_days_count ?? 0 }}
                    </div>
                    <p class="mt-1 text-xs text-muted-foreground">days with activity logged</p>
                  </CardContent>
                </Card>
              </div>

              <!-- Status breakdown strip -->
              <div class="flex items-center gap-6 rounded-xl border border-border bg-card px-5 py-3">
                <span class="text-xs text-muted-foreground">Pipeline</span>
                <div class="flex items-center gap-1.5">
                  <span class="size-2 rounded-full bg-zinc-500" />
                  <span class="text-sm font-semibold">{{ store.overview?.draft ?? 0 }}</span>
                  <span class="text-xs text-muted-foreground">Draft</span>
                </div>
                <div class="flex items-center gap-1.5">
                  <span class="size-2 rounded-full bg-blue-400" />
                  <span class="text-sm font-semibold">{{ store.overview?.in_progress ?? 0 }}</span>
                  <span class="text-xs text-muted-foreground">In Progress</span>
                </div>
                <div class="flex items-center gap-1.5">
                  <span class="size-2 rounded-full bg-emerald-400" />
                  <span class="text-sm font-semibold">{{ store.overview?.completed ?? 0 }}</span>
                  <span class="text-xs text-muted-foreground">Completed</span>
                </div>
                <!-- Visual proportional bar -->
                <div class="ml-auto flex h-2 w-32 overflow-hidden rounded-full bg-border">
                  <div class="h-full bg-zinc-500/60 transition-all" :style="{ width: pctDraft + '%' }" />
                  <div class="h-full bg-blue-400/80 transition-all" :style="{ width: pctInProgress + '%' }" />
                  <div class="h-full bg-emerald-400/80 transition-all" :style="{ width: pctCompleted + '%' }" />
                </div>
              </div>
            </div>
            <!-- end blur wrapper -->
          </div>
          <!-- end relative wrapper -->

          <!-- Row 2: Timeline chart -->
          <div class="relative">
            <div
              v-if="store.forbidden.timeline"
              class="absolute inset-0 z-10 flex flex-col items-center justify-center gap-3 rounded-xl bg-background/60 backdrop-blur-sm"
            >
              <div class="flex items-center gap-2 text-sm font-medium text-muted-foreground">
                <IconLock class="size-4" />
                Premium feature
              </div>
              <Button size="sm" as-child>
                <RouterLink to="/billing">Upgrade to unlock</RouterLink>
              </Button>
            </div>
            <div :class="store.forbidden.timeline ? 'blur-sm pointer-events-none select-none' : ''">
              <Card class="border-border bg-card pt-0">
                <CardHeader class="flex items-center gap-2 space-y-0 border-b border-border py-5 sm:flex-row">
                  <div class="grid flex-1 gap-1">
                    <CardTitle>Activity Timeline</CardTitle>
                    <CardDescription>Created vs completed achievements over time</CardDescription>
                  </div>
                  <!-- Legend -->
                  <div class="flex items-center gap-4 text-xs text-muted-foreground mr-2">
                    <div class="flex items-center gap-1.5">
                      <span class="inline-block size-2.5 rounded-full bg-[var(--chart-1)]" />
                      Created
                    </div>
                    <div class="flex items-center gap-1.5">
                      <span class="inline-block size-2.5 rounded-full bg-[var(--chart-2)]" />
                      Completed
                    </div>
                  </div>
                  <!-- Grouping selector (premium) or lock badge (free) -->
                  <div v-if="!store.forbidden.timeline" class="flex rounded-lg border border-border overflow-hidden">
                    <button
                      v-for="opt in ['day', 'week', 'month']"
                      :key="opt"
                      class="px-3 py-1 text-xs transition-colors capitalize"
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
                    class="flex items-center gap-1.5 rounded-lg border border-border px-3 py-1 text-xs text-muted-foreground"
                  >
                    <IconLock class="size-3" />
                    Monthly
                    <span class="ml-1 rounded bg-primary/10 px-1.5 py-0.5 text-[10px] font-medium text-primary">
                      Premium
                    </span>
                  </div>
                </CardHeader>
                <CardContent class="px-2 pt-4 pb-4 sm:px-6 sm:pt-6">
                  <div
                    v-if="!chartData.length"
                    class="flex h-[250px] items-center justify-center text-sm text-muted-foreground"
                  >
                    No timeline data available
                  </div>
                  <ChartContainer v-else :config="chartConfig" class="aspect-auto h-[250px] w-full" :cursor="false">
                    <VisXYContainer :data="chartData" :svg-defs="svgDefs" :margin="{ left: -40 }">
                      <VisArea :x="(d, i) => i" :y="(d) => d.created" color="url(#fillCreated)" :opacity="0.6" />
                      <VisLine
                        :x="(d, i) => i"
                        :y="(d) => d.created"
                        :color="chartConfig.created.color"
                        :line-width="1.5"
                      />
                      <VisArea :x="(d, i) => i" :y="(d) => d.completed" color="url(#fillCompleted)" :opacity="0.6" />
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
                        :num-ticks="6"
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
                </CardContent>
              </Card>
            </div>
            <!-- end blur wrapper -->
          </div>
          <!-- end relative wrapper -->

          <!-- Portfolio Readiness (full width, premium gated) -->
          <div class="relative">
            <div :class="store.forbidden.portfolio ? 'blur-sm pointer-events-none select-none' : ''">
              <Card class="border-border bg-card">
                <CardHeader class="border-b border-border pb-4">
                  <CardTitle>Portfolio Readiness</CardTitle>
                  <CardDescription>
                    How many completed achievements are documented and portfolio-ready
                  </CardDescription>
                </CardHeader>
                <CardContent class="pt-5">
                  <div
                    v-if="!store.portfolio || store.portfolio.total_completed === 0"
                    class="py-8 text-center text-sm text-muted-foreground"
                  >
                    Complete some achievements and add proofs to see your portfolio score.
                  </div>
                  <div v-else class="grid grid-cols-1 gap-6 md:grid-cols-3">
                    <!-- Col 1: Portfolio Score -->
                    <div class="flex flex-col gap-4">
                      <div>
                        <div class="text-5xl font-bold tracking-tight">
                          {{ (store.portfolio.portfolio_ready_share * 100).toFixed(0) + '%' }}
                        </div>
                        <div class="mt-1 text-sm text-muted-foreground">Portfolio Ready</div>
                      </div>
                      <div class="h-3 w-full overflow-hidden rounded-full bg-border">
                        <div
                          class="h-full rounded-full bg-gradient-to-r from-primary to-primary/50 transition-all"
                          :style="{ width: (store.portfolio.portfolio_ready_share * 100).toFixed(1) + '%' }"
                        />
                      </div>
                      <div class="flex flex-col gap-2 text-sm">
                        <div class="flex items-center justify-between">
                          <span class="text-xs text-muted-foreground">With full docs</span>
                          <span class="font-medium">
                            {{ store.portfolio.portfolio_ready_count }} of
                            {{ store.portfolio.total_completed }} completed
                          </span>
                        </div>
                        <div class="flex items-center justify-between">
                          <span class="text-xs text-muted-foreground">Have any evidence</span>
                          <span class="font-medium">
                            {{ fmtRate(store.portfolio.funnel?.proof_coverage_rate) }}
                          </span>
                        </div>
                      </div>
                    </div>

                    <!-- Col 2: Proof Funnel -->
                    <div class="flex flex-col gap-2">
                      <div
                        class="flex items-center justify-between rounded-lg border border-border bg-background/40 px-4 py-2.5"
                      >
                        <span class="text-xs text-muted-foreground">Completed</span>
                        <span class="text-sm font-bold">{{ store.portfolio.funnel.completed_total }}</span>
                      </div>
                      <div class="mx-auto h-4 w-px bg-border" />
                      <div
                        class="flex items-center justify-between rounded-lg border border-border bg-background/40 px-4 py-2.5"
                      >
                        <span class="text-xs text-muted-foreground">With any proof</span>
                        <div class="flex items-center gap-2">
                          <span class="text-xs text-muted-foreground">
                            {{ fmtRate(store.portfolio.funnel.proof_coverage_rate) }}
                          </span>
                          <span class="text-sm font-bold">{{ store.portfolio.funnel.with_any_proof }}</span>
                        </div>
                      </div>
                      <div class="mx-auto h-4 w-px bg-border" />
                      <div
                        class="flex items-center justify-between rounded-lg border border-emerald-500/20 bg-emerald-500/5 px-4 py-2.5"
                      >
                        <span class="text-xs text-muted-foreground">Portfolio ready</span>
                        <div class="flex items-center gap-2">
                          <span class="text-xs text-emerald-400">
                            {{ fmtRate(store.portfolio.funnel.ready_from_proof_rate) }}
                          </span>
                          <span class="text-sm font-bold text-emerald-400">
                            {{ store.portfolio.funnel.portfolio_ready }}
                          </span>
                        </div>
                      </div>
                    </div>

                    <!-- Col 3: By Type table -->
                    <div>
                      <div v-if="!portfolioByType.length" class="py-4 text-center text-sm text-muted-foreground">
                        No completed achievements yet.
                      </div>
                      <table v-else class="w-full text-sm">
                        <thead>
                          <tr class="border-b border-border">
                            <th class="pb-2 text-left text-xs font-medium text-muted-foreground">Type</th>
                            <th class="pb-2 text-right text-xs font-medium text-muted-foreground">Done</th>
                            <th class="pb-2 text-right text-xs font-medium text-muted-foreground">Ready</th>
                            <th class="pb-2 text-right text-xs font-medium text-muted-foreground">Rate</th>
                          </tr>
                        </thead>
                        <tbody>
                          <tr
                            v-for="item in portfolioByType"
                            :key="item.type"
                            class="border-b border-border/40 last:border-0"
                          >
                            <td class="py-2 font-medium">{{ item.label }}</td>
                            <td class="py-2 text-right text-muted-foreground">{{ item.completed }}</td>
                            <td class="py-2 text-right">{{ item.portfolio_ready }}</td>
                            <td class="py-2 text-right">
                              <span
                                class="text-xs"
                                :class="item.portfolio_ready_share > 0 ? 'text-emerald-400' : 'text-muted-foreground'"
                              >
                                {{ fmtRate(item.portfolio_ready_share) }}
                              </span>
                            </td>
                          </tr>
                        </tbody>
                      </table>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
            <!-- Premium overlay -->
            <div
              v-if="store.forbidden.portfolio"
              class="absolute inset-0 flex flex-col items-center justify-center gap-3 rounded-xl bg-background/60 backdrop-blur-sm"
            >
              <div class="flex items-center gap-2 text-sm font-medium text-muted-foreground">
                <IconLock class="size-4" />
                Premium feature
              </div>
              <Button size="sm" as-child>
                <RouterLink to="/billing">Upgrade to unlock</RouterLink>
              </Button>
            </div>
          </div>

          <!-- Row 3: Period comparison + Skills table -->
          <div class="grid grid-cols-1 gap-6 md:grid-cols-2">
            <!-- Period comparison (premium gated) -->
            <div class="relative">
              <div :class="store.forbidden.comparison ? 'blur-sm pointer-events-none select-none' : ''">
                <Card class="border-border bg-card">
                  <CardHeader class="flex flex-row items-start justify-between border-b border-border pb-4">
                    <div>
                      <CardTitle>Period Comparison</CardTitle>
                      <CardDescription>Current vs previous period</CardDescription>
                    </div>
                    <div class="flex rounded-lg border border-border overflow-hidden shrink-0">
                      <button
                        v-for="opt in [7, 30, 90]"
                        :key="opt"
                        class="px-3 py-1 text-xs transition-colors"
                        :class="
                          comparisonDays === opt
                            ? 'bg-primary text-primary-foreground'
                            : 'text-muted-foreground hover:text-foreground'
                        "
                        @click="comparisonDays = opt"
                      >
                        {{ opt }}d
                      </button>
                    </div>
                  </CardHeader>
                  <CardContent class="pt-4">
                    <div v-if="!store.comparison" class="text-sm text-muted-foreground">
                      No comparison data available
                    </div>
                    <div v-else class="flex flex-col gap-4">
                      <!-- Period columns -->
                      <div class="grid grid-cols-2 gap-4">
                        <!-- Current period -->
                        <div>
                          <p class="mb-1 text-xs font-semibold uppercase tracking-widest text-muted-foreground">
                            Current
                          </p>
                          <p class="mb-3 text-xs text-muted-foreground/70">
                            {{ fmtDate(store.comparison.current.start_date) }} -
                            {{ fmtDate(store.comparison.current.end_date) }}
                          </p>
                          <div class="flex flex-col gap-2.5">
                            <div class="flex items-center justify-between">
                              <span class="text-xs text-muted-foreground">Created</span>
                              <span class="text-sm font-semibold">
                                {{ store.comparison.current.created }}
                              </span>
                            </div>
                            <div class="flex items-center justify-between">
                              <span class="text-xs text-muted-foreground">Completed</span>
                              <span class="text-sm font-semibold">
                                {{ store.comparison.current.completed }}
                              </span>
                            </div>
                            <div class="flex items-center justify-between">
                              <span class="text-xs text-muted-foreground">Rate</span>
                              <span class="text-sm font-semibold">
                                {{ fmtRate(store.comparison.current.completion_rate) }}
                              </span>
                            </div>
                            <div class="flex items-center justify-between">
                              <span class="text-xs text-muted-foreground">Avg time</span>
                              <span class="text-sm font-semibold">
                                {{ fmtDays(store.comparison.current.avg_completion_time_days) }}
                              </span>
                            </div>
                          </div>
                        </div>
                        <!-- Previous period -->
                        <div>
                          <p class="mb-1 text-xs font-semibold uppercase tracking-widest text-muted-foreground">
                            Previous
                          </p>
                          <p class="mb-3 text-xs text-muted-foreground/70">
                            {{ fmtDate(store.comparison.previous.start_date) }} -
                            {{ fmtDate(store.comparison.previous.end_date) }}
                          </p>
                          <div class="flex flex-col gap-2.5">
                            <div class="flex items-center justify-between">
                              <span class="text-xs text-muted-foreground">Created</span>
                              <span class="text-sm font-semibold">
                                {{ store.comparison.previous.created }}
                              </span>
                            </div>
                            <div class="flex items-center justify-between">
                              <span class="text-xs text-muted-foreground">Completed</span>
                              <span class="text-sm font-semibold">
                                {{ store.comparison.previous.completed }}
                              </span>
                            </div>
                            <div class="flex items-center justify-between">
                              <span class="text-xs text-muted-foreground">Rate</span>
                              <span class="text-sm font-semibold">
                                {{ fmtRate(store.comparison.previous.completion_rate) }}
                              </span>
                            </div>
                            <div class="flex items-center justify-between">
                              <span class="text-xs text-muted-foreground">Avg time</span>
                              <span class="text-sm font-semibold">
                                {{ fmtDays(store.comparison.previous.avg_completion_time_days) }}
                              </span>
                            </div>
                          </div>
                        </div>
                      </div>

                      <!-- Diff indicators -->
                      <div class="border-t border-border pt-4 flex flex-col gap-2.5">
                        <div class="flex items-center justify-between">
                          <span class="text-xs text-muted-foreground">Completed change</span>
                          <div
                            class="flex items-center gap-1 text-sm font-semibold"
                            :class="diffClass(store.comparison.completed_diff_percent)"
                          >
                            <IconArrowUp v-if="store.comparison.completed_diff_percent >= 0" class="size-3" />
                            <IconArrowDown v-else class="size-3" />
                            {{ fmtDiff(store.comparison.completed_diff_percent) }}
                            <span class="ml-1 text-xs font-normal text-muted-foreground">
                              ({{ store.comparison.completed_diff >= 0 ? '+' : ''
                              }}{{ store.comparison.completed_diff }})
                            </span>
                          </div>
                        </div>
                        <div class="flex items-center justify-between">
                          <span class="text-xs text-muted-foreground">Completion rate change</span>
                          <div
                            class="flex items-center gap-1 text-sm font-semibold"
                            :class="diffClass(store.comparison.completion_rate_diff)"
                          >
                            <IconArrowUp v-if="store.comparison.completion_rate_diff >= 0" class="size-3" />
                            <IconArrowDown v-else class="size-3" />
                            {{ fmtDiff(store.comparison.completion_rate_diff * 100) }}
                          </div>
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </div>
              <!-- Premium overlay -->
              <div
                v-if="store.forbidden.comparison"
                class="absolute inset-0 flex flex-col items-center justify-center gap-3 rounded-xl bg-background/60 backdrop-blur-sm"
              >
                <div class="flex items-center gap-2 text-sm font-medium text-muted-foreground">
                  <IconLock class="size-4" />
                  Premium feature
                </div>
                <Button size="sm" as-child>
                  <RouterLink to="/billing">Upgrade to unlock</RouterLink>
                </Button>
              </div>
            </div>

            <!-- Skills table (partially gated) -->
            <div class="relative">
              <div
                v-if="store.forbidden.skills"
                class="absolute inset-0 z-10 flex flex-col items-center justify-center gap-3 rounded-xl bg-background/60 backdrop-blur-sm"
              >
                <div class="flex items-center gap-2 text-sm font-medium text-muted-foreground">
                  <IconLock class="size-4" />
                  Premium feature
                </div>
                <Button size="sm" as-child>
                  <RouterLink to="/billing">Upgrade to unlock</RouterLink>
                </Button>
              </div>
              <div :class="store.forbidden.skills ? 'blur-sm pointer-events-none select-none' : ''">
                <Card class="border-border bg-card">
                  <CardHeader class="border-b border-border pb-4">
                    <CardTitle>Top Skills &amp; Tags</CardTitle>
                    <CardDescription>Sorted by completed achievements</CardDescription>
                  </CardHeader>
                  <CardContent class="pt-4 pb-0">
                    <div
                      v-if="!store.skills || !store.skills.length"
                      class="py-8 text-center text-sm text-muted-foreground"
                    >
                      No skills data available
                    </div>
                    <div v-else class="overflow-x-auto">
                      <table class="w-full text-sm">
                        <thead>
                          <tr class="border-b border-border">
                            <th class="pb-2 text-left text-xs font-medium text-muted-foreground">Tag</th>
                            <th class="pb-2 text-right text-xs font-medium text-muted-foreground">Total</th>
                            <th class="pb-2 text-right text-xs font-medium text-muted-foreground">Done</th>
                            <th class="pb-2 text-right text-xs font-medium text-muted-foreground">In Progress</th>
                            <th class="pb-2 text-right text-xs font-medium text-muted-foreground pr-1">Rate</th>
                            <th class="pb-2 text-right text-xs font-medium text-muted-foreground">Avg Time</th>
                            <th class="pb-2 text-right text-xs font-medium text-muted-foreground">Last Active</th>
                            <th class="pb-2 text-right text-xs font-medium text-muted-foreground">7d</th>
                            <th class="pb-2 text-right text-xs font-medium text-muted-foreground">30d</th>
                          </tr>
                        </thead>
                        <tbody>
                          <template v-for="(skill, index) in store.skills" :key="skill.name">
                            <tr
                              v-if="!store.forbidden.skills || index < 3"
                              class="border-b border-border/40 last:border-0"
                            >
                              <td class="py-2.5 pr-2 font-medium">{{ skill.name }}</td>
                              <td class="py-2.5 text-right text-muted-foreground">{{ skill.total }}</td>
                              <td class="py-2.5 text-right font-medium">{{ skill.completed }}</td>
                              <td class="py-2.5 text-right text-muted-foreground">
                                {{ skill.in_progress ?? 0 }}
                              </td>
                              <td class="py-2.5 pr-1">
                                <div class="flex flex-col items-end gap-1">
                                  <span class="text-xs text-muted-foreground">
                                    {{ fmtRate(skill.completion_rate) }}
                                  </span>
                                  <div class="h-1 w-16 overflow-hidden rounded-full bg-border">
                                    <div
                                      class="h-full rounded-full bg-primary/60 transition-all"
                                      :style="{ width: fmtRate(skill.completion_rate) }"
                                    />
                                  </div>
                                </div>
                              </td>
                              <td class="py-2.5 text-right text-muted-foreground">
                                {{ fmtDays(skill.avg_completion_time_days) }}
                              </td>
                              <td class="py-2.5 text-right text-muted-foreground whitespace-nowrap">
                                {{ fmtDate(skill.recent_activity_date) }}
                              </td>
                              <td class="py-2.5 text-right">
                                <span
                                  v-if="skill.trend_7d != null"
                                  class="inline-flex items-center rounded px-1.5 py-0.5 text-xs font-medium"
                                  :class="trendBadgeClass(skill.trend_7d)"
                                >
                                  {{ fmtTrend(skill.trend_7d) }}
                                </span>
                                <span v-else class="text-xs text-muted-foreground">-</span>
                              </td>
                              <td class="py-2.5 text-right">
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
                    </div>
                    <!-- Gradient fade + upgrade CTA for free users with more than 3 skills -->
                    <template v-if="store.forbidden.skills && store.skills && store.skills.length > 3">
                      <div class="relative -mt-16 h-24 bg-gradient-to-t from-card to-transparent pointer-events-none" />
                      <div class="flex justify-center pb-4">
                        <Button size="sm" variant="outline" as-child>
                          <RouterLink to="/billing"> Unlock all {{ store.skills.length }} skills </RouterLink>
                        </Button>
                      </div>
                    </template>
                    <div v-else class="pb-4" />
                  </CardContent>
                </Card>
              </div>
              <!-- end blur wrapper -->
            </div>
            <!-- end relative wrapper -->
          </div>
        </div>
      </ScrollArea>
    </SidebarInset>
  </SidebarProvider>
</template>
