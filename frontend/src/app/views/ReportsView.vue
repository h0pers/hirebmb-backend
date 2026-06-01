<script setup>
import { ref, computed, reactive, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { DateFormatter, getLocalTimeZone, parseDate } from '@internationalized/date'
import { CalendarIcon } from 'lucide-vue-next'
import {
  IconFileDescription,
  IconPlus,
  IconTrash,
  IconLoader2,
  IconCheck,
  IconX,
  IconCalendar,
  IconChartBar,
  IconTrophy,
  IconTag,
  IconClock,
  IconRefresh,
  IconDownload,
  IconBolt,
  IconAlertTriangle,
  IconChevronLeft,
  IconLock,
  IconArrowRight,
} from '@tabler/icons-vue'
import AppSidebar from '@/components/AppSidebar.vue'
import SiteHeader from '@/components/SiteHeader.vue'
import QuotaBanner from '@/components/QuotaBanner.vue'
import { SidebarInset, SidebarProvider } from '@/components/ui/sidebar'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription } from '@/components/ui/sheet'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Calendar } from '@/components/ui/calendar'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { cn } from '@/lib/utils'
import { useReportsStore } from '@/app/stores/reports'
import { useAuthStore } from '@/app/stores/auth'
import { Metric, useQuotasStore } from '@/app/stores/quotas'
import { Feature } from '@/app/lib/features'

const df = new DateFormatter('en-US', { dateStyle: 'medium' })

const store = useReportsStore()
const auth = useAuthStore()
const router = useRouter()
const quotas = useQuotasStore()

const canGenerateReport = computed(() => auth.hasFeature(Feature.GENERATE_REPORT))
const reportQuota = computed(() => quotas.get(Metric.REPORTS))

// ─── Create sheet ─────────────────────────────────────────────────────────────

const createOpen = ref(false)
const saving = ref(false)
const formError = ref(null)
const form = ref({ title: '', period_start: '', period_end: '' })
const activePreset = ref(null)
const presetTitle = ref(null) // tracks title set by last preset; null = user edited manually

function pad(n) {
  return String(n).padStart(2, '0')
}
function isoDate(y, m, d) {
  return `${y}-${pad(m)}-${pad(d)}`
}

function buildPresets() {
  const now = new Date()
  const y = now.getFullYear()
  const today = isoDate(y, now.getMonth() + 1, now.getDate())
  function daysAgo(n) {
    const d = new Date(now)
    d.setDate(d.getDate() - n)
    return isoDate(d.getFullYear(), d.getMonth() + 1, d.getDate())
  }

  const recent = [
    { label: 'Last 30 days', start: daysAgo(30), end: today, title: 'Last 30 Days' },
    { label: 'Last 90 days', start: daysAgo(90), end: today, title: 'Last 90 Days' },
    { label: 'Last 6 months', start: daysAgo(180), end: today, title: 'Last 6 Months' },
  ]

  const quarters = []
  for (const year of [y, y - 1]) {
    for (let q = 4; q >= 1; q--) {
      const sm = (q - 1) * 3 + 1
      const em = q * 3
      const ed = new Date(year, em, 0).getDate()
      if (year === y && sm > now.getMonth() + 1) continue
      quarters.push({
        label: `Q${q} ${year}`,
        start: isoDate(year, sm, 1),
        end: isoDate(year, em, ed),
        title: `Q${q} ${year} Performance Review`,
      })
    }
  }

  const years = [y, y - 1].map((year) => ({
    label: String(year),
    start: isoDate(year, 1, 1),
    end: isoDate(year, 12, 31),
    title: `${year} Annual Review`,
  }))

  return [
    { group: 'Recent', items: recent },
    { group: 'Quarters', items: quarters },
    { group: 'Full year', items: years },
  ]
}

const presetGroups = buildPresets()

function parseOrUndef(s) {
  if (!s) return undefined
  try {
    return parseDate(s)
  } catch {
    return undefined
  }
}

const startDate = computed({
  get: () => parseOrUndef(form.value.period_start),
  set: (val) => {
    form.value.period_start = val ? val.toString() : ''
    activePreset.value = null
  },
})

const endDate = computed({
  get: () => parseOrUndef(form.value.period_end),
  set: (val) => {
    form.value.period_end = val ? val.toString() : ''
    activePreset.value = null
  },
})

function applyPreset(preset) {
  activePreset.value = preset.label
  form.value.period_start = preset.start
  form.value.period_end = preset.end
  // Update title if empty or still matches what a previous preset set
  if (!form.value.title || form.value.title === presetTitle.value) {
    form.value.title = preset.title
    presetTitle.value = preset.title
  }
}

function openCreate() {
  form.value = { title: '', period_start: '', period_end: '' }
  formError.value = null
  activePreset.value = null
  presetTitle.value = null
  createOpen.value = true
}

async function submitCreate() {
  formError.value = null
  if (!form.value.title || !form.value.period_start || !form.value.period_end) {
    formError.value = 'All fields are required.'
    return
  }
  saving.value = true
  try {
    const created = await store.create(form.value)
    createOpen.value = false
    selectReport(created)
    quotas.fetch()
  } catch (e) {
    formError.value = e?.data?.period_end?.[0] ?? e?.data?.detail ?? 'Something went wrong.'
  } finally {
    saving.value = false
  }
}

// ─── Selected report ──────────────────────────────────────────────────────────

const selectedId = ref(null)
const collapsedEvents = reactive(new Set())

function toggleEvent(id) {
  if (collapsedEvents.has(id)) collapsedEvents.delete(id)
  else collapsedEvents.add(id)
}
const selected = computed(() => store.reports.find((r) => r.id === selectedId.value) ?? null)

// ─── Inline title edit ────────────────────────────────────────────────────────

const editingTitle = ref(false)
const titleDraft = ref('')

function startTitleEdit() {
  if (!selected.value) return
  titleDraft.value = selected.value.title
  editingTitle.value = true
}

async function commitTitleEdit() {
  if (!editingTitle.value) return
  editingTitle.value = false
  const trimmed = titleDraft.value.trim()
  if (trimmed && trimmed !== selected.value.title) {
    await store.update(selected.value.id, { title: trimmed })
  }
}

function cancelTitleEdit() {
  editingTitle.value = false
}

async function selectReport(r) {
  editingTitle.value = false
  collapsedEvents.clear()
  selectedId.value = r.id
  if (r.status === 'ready' && r.snapshot === undefined) {
    await store.fetchOne(r.id)
  }
}

function deselectReport() {
  selectedId.value = null
}

async function deleteReport(id) {
  if (selectedId.value === id) deselectReport()
  await store.remove(id)
}

async function regenerateReport(id) {
  await store.regenerate(id)
}

// ─── Helpers ──────────────────────────────────────────────────────────────────

function fmtDate(d) {
  if (!d) return '-'
  return new Date(d + 'T00:00:00').toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })
}

function fmtRate(r) {
  if (r == null) return '-'
  return (r * 100).toFixed(0) + '%'
}

// ─── Lifecycle ────────────────────────────────────────────────────────────────

onMounted(() => {
  store.fetchAll()
  quotas.fetch()
})
onUnmounted(() => store.stopAll())
</script>

<template>
  <SidebarProvider>
    <AppSidebar />
    <SidebarInset class="flex flex-col h-svh overflow-hidden">
      <SiteHeader title="Reports" />

      <!-- Paywall -->
      <div
        v-if="!canGenerateReport"
        class="flex flex-1 items-center justify-center p-6"
      >
        <div class="flex flex-col items-center text-center max-w-sm gap-6">
          <div class="size-16 rounded-2xl bg-amber-400/10 border border-amber-400/20 flex items-center justify-center">
            <IconLock class="size-7 text-amber-400" />
          </div>
          <div class="space-y-2">
            <p class="text-[11px] font-medium uppercase tracking-widest text-amber-400">Pro Feature</p>
            <h2 class="text-xl font-semibold tracking-tight">Performance Reports</h2>
            <p class="text-sm text-muted-foreground leading-relaxed">
              Generate AI-powered achievement snapshots for any time period - ready for performance reviews and job
              interviews.
            </p>
          </div>
          <div class="grid grid-cols-2 gap-2 w-full">
            <div
              v-for="item in ['AI summaries', 'PDF export', 'Career event grouping', 'Custom time periods']"
              :key="item"
              class="flex items-center gap-2 px-3 py-2.5 rounded-lg bg-muted/40 border border-border/60 text-xs text-muted-foreground text-left"
            >
              <IconCheck class="size-3.5 shrink-0 text-emerald-400" />
              {{ item }}
            </div>
          </div>
          <Button class="w-full" @click="router.push('/billing')">
            Upgrade to Pro
            <IconArrowRight class="size-4" />
          </Button>
        </div>
      </div>

      <div v-else class="flex flex-1 min-h-0">
        <!-- ── Left panel: list ── -->
        <!-- Mobile + tablet: hidden when a report is selected (detail takes full screen) -->
        <!-- Desktop (lg+): fixed width when detail is open, full width otherwise -->
        <div
          class="flex flex-col border-r border-border"
          :class="selected ? 'hidden lg:flex lg:w-80 lg:shrink-0' : 'flex flex-1'"
        >
          <!-- Toolbar -->
          <div class="border-b border-border shrink-0">
            <div class="flex items-center justify-between gap-2 px-4 lg:px-6 py-3">
              <span class="text-xs font-medium text-muted-foreground uppercase tracking-wide">
                {{ store.reports.length }} report{{ store.reports.length === 1 ? '' : 's' }}
              </span>
              <Button size="sm" :disabled="reportQuota?.is_exhausted" @click="openCreate">
                <IconPlus class="size-3.5" />
                New
              </Button>
            </div>
            <div v-if="reportQuota && !reportQuota.is_unlimited" class="px-4 lg:px-6 pb-3">
              <QuotaBanner :quota="reportQuota" threshold="warning" />
            </div>
          </div>

          <ScrollArea class="flex-1 min-h-0">
            <!-- Loading -->
            <div v-if="store.loading" class="px-4 lg:px-6 py-3 space-y-2">
              <Skeleton v-for="i in 4" :key="i" class="h-16 w-full rounded-lg" />
            </div>

            <!-- Empty -->
            <div
              v-else-if="!store.reports.length"
              class="flex flex-col items-center justify-center gap-3 py-20 px-4 lg:px-6 text-center"
            >
              <div class="size-12 rounded-2xl bg-muted flex items-center justify-center">
                <IconFileDescription class="size-6 text-muted-foreground" />
              </div>
              <div>
                <p class="text-sm font-medium">No reports yet</p>
                <p class="text-xs text-muted-foreground mt-1">
                  Create a snapshot of your achievements for any time period.
                </p>
              </div>
              <Button size="sm" variant="outline" @click="openCreate">
                <IconPlus class="size-3.5" />
                New Report
              </Button>
            </div>

            <!-- Report list -->
            <div v-else class="px-4 lg:px-6 py-2 space-y-1">
              <button
                v-for="report in store.reports"
                :key="report.id"
                class="group w-full text-left rounded-lg px-3 py-3 transition-colors relative overflow-hidden"
                :class="selectedId === report.id ? 'bg-accent' : 'hover:bg-muted/60'"
                @click="selectReport(report)"
              >
                <!-- Status accent bar -->
                <div
                  class="absolute left-0 top-2 bottom-2 w-0.5 rounded-full"
                  :class="{
                    'bg-emerald-400': report.status === 'ready',
                    'bg-amber-400': report.status === 'generating',
                    'bg-destructive': report.status === 'failed',
                  }"
                />

                <div class="pl-2.5">
                  <!-- Title + status -->
                  <div class="flex items-start gap-2 justify-between">
                    <p class="text-sm font-medium leading-snug truncate flex-1">{{ report.title }}</p>
                    <span v-if="report.status === 'generating'" class="shrink-0 mt-0.5">
                      <IconLoader2 class="size-3.5 text-amber-400 animate-spin" />
                    </span>
                    <span v-else-if="report.status === 'failed'" class="shrink-0 mt-0.5">
                      <IconAlertTriangle class="size-3.5 text-destructive" />
                    </span>
                  </div>

                  <!-- Date range -->
                  <p class="mt-1 text-xs text-muted-foreground flex items-center gap-1">
                    <IconCalendar class="size-3 shrink-0" />
                    {{ fmtDate(report.period_start) }} – {{ fmtDate(report.period_end) }}
                  </p>
                </div>
              </button>
            </div>
          </ScrollArea>
        </div>

        <!-- ── Right panel: detail ── -->
        <div v-if="selected" class="flex flex-col flex-1 min-h-0">
          <!-- Detail header -->
          <div class="flex items-center justify-between gap-4 px-4 lg:px-6 py-4 border-b border-border shrink-0">
            <div class="flex items-center gap-2 min-w-0">
              <!-- Back button - mobile + tablet only -->
              <Button
                variant="ghost"
                size="sm"
                class="lg:hidden shrink-0 -ml-1 text-muted-foreground"
                @click="deselectReport"
              >
                <IconChevronLeft class="size-4" />
              </Button>
              <div class="min-w-0">
                <!-- Inline title edit -->
                <input
                  v-if="editingTitle"
                  v-model="titleDraft"
                  autofocus
                  class="text-base font-semibold leading-snug bg-transparent border-b border-primary outline-none w-full pb-0.5"
                  @blur="commitTitleEdit"
                  @keydown.enter.prevent="commitTitleEdit"
                  @keydown.escape.prevent="cancelTitleEdit"
                />
                <h2
                  v-else
                  class="text-base font-semibold leading-snug truncate cursor-text rounded px-1 -mx-1 hover:bg-white/[0.06] transition-colors"
                  @click="startTitleEdit"
                >
                  {{ selected.title }}
                </h2>
                <p class="text-xs text-muted-foreground mt-0.5 flex items-center gap-1.5">
                  <IconCalendar class="size-3.5 shrink-0" />
                  {{ fmtDate(selected.period_start) }} – {{ fmtDate(selected.period_end) }}
                </p>
              </div>
            </div>
            <div class="flex items-center gap-1 shrink-0">
              <Button
                variant="ghost"
                size="sm"
                :disabled="!selected.pdf_file"
                :as="selected.pdf_file ? 'a' : 'button'"
                :href="selected.pdf_file || undefined"
                download
                class="text-muted-foreground hover:text-foreground"
                title="Download PDF"
              >
                <IconDownload class="size-4" />
              </Button>
              <Button
                variant="ghost"
                size="sm"
                :disabled="selected.status === 'generating'"
                class="text-muted-foreground hover:text-foreground"
                title="Regenerate"
                @click="regenerateReport(selected.id)"
              >
                <IconRefresh class="size-4" />
              </Button>
              <Button
                variant="ghost"
                size="sm"
                :disabled="selected.status === 'generating'"
                class="text-destructive/60 hover:text-destructive"
                title="Delete"
                @click="deleteReport(selected.id)"
              >
                <IconTrash class="size-4" />
              </Button>
              <Button
                variant="ghost"
                size="sm"
                class="hidden lg:flex text-muted-foreground hover:text-foreground"
                @click="deselectReport"
              >
                <IconX class="size-4" />
              </Button>
            </div>
          </div>

          <ScrollArea class="flex-1 min-h-0">
            <div class="p-4 lg:p-6 space-y-6">
              <!-- Generating -->
              <div v-if="selected.status === 'generating'" class="flex flex-col items-center gap-3 py-16 text-center">
                <IconLoader2 class="size-8 animate-spin text-amber-400" />
                <p class="text-sm font-medium text-amber-400">Generating snapshot...</p>
                <p class="text-xs text-muted-foreground max-w-xs">
                  This usually takes a few seconds. The page will update automatically.
                </p>
              </div>

              <!-- Failed -->
              <div v-else-if="selected.status === 'failed'" class="flex flex-col items-center gap-3 py-16 text-center">
                <div class="size-12 rounded-2xl bg-destructive/10 flex items-center justify-center">
                  <IconAlertTriangle class="size-6 text-destructive" />
                </div>
                <p class="text-sm font-medium">Snapshot generation failed</p>
                <p class="text-xs text-muted-foreground max-w-xs">
                  Something went wrong. Use the refresh button above to try again.
                </p>
              </div>

              <!-- Ready -->
              <template v-else-if="selected.snapshot">
                <!-- Summary stats -->
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div
                    class="overflow-hidden rounded-xl border border-border border-l-[3px] border-l-blue-500 bg-card px-4 py-3.5"
                  >
                    <div class="flex items-start justify-between">
                      <p class="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">Total</p>
                      <IconTrophy class="size-3.5 shrink-0 text-blue-400/60" />
                    </div>
                    <div class="mt-2 text-3xl font-bold tracking-tight tabular-nums">
                      {{ selected.snapshot.summary.total }}
                    </div>
                    <p class="mt-0.5 text-xs text-muted-foreground">Achievements</p>
                  </div>

                  <div
                    class="overflow-hidden rounded-xl border border-border border-l-[3px] border-l-emerald-500 bg-card px-4 py-3.5"
                  >
                    <div class="flex items-start justify-between">
                      <p class="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">Completed</p>
                      <IconCheck class="size-3.5 shrink-0 text-emerald-400/60" />
                    </div>
                    <div class="mt-2 text-3xl font-bold tracking-tight tabular-nums">
                      {{ selected.snapshot.summary.completed }}
                    </div>
                    <p class="mt-0.5 text-xs text-muted-foreground">
                      {{ fmtRate(selected.snapshot.summary.completion_rate) }} rate
                    </p>
                  </div>

                  <div
                    class="overflow-hidden rounded-xl border border-border border-l-[3px] border-l-violet-500 bg-card px-4 py-3.5"
                  >
                    <div class="flex items-start justify-between">
                      <p class="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">In Progress</p>
                      <IconBolt class="size-3.5 shrink-0 text-violet-400/60" />
                    </div>
                    <div class="mt-2 text-3xl font-bold tracking-tight tabular-nums">
                      {{ selected.snapshot.summary.in_progress }}
                    </div>
                    <p class="mt-0.5 text-xs text-muted-foreground">Active</p>
                  </div>

                  <div
                    class="overflow-hidden rounded-xl border border-border border-l-[3px] border-l-sky-500 bg-card px-4 py-3.5"
                  >
                    <div class="flex items-start justify-between">
                      <p class="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">Avg Time</p>
                      <IconClock class="size-3.5 shrink-0 text-sky-400/60" />
                    </div>
                    <div class="mt-2 text-3xl font-bold tracking-tight tabular-nums">
                      <template v-if="selected.snapshot.summary.avg_completion_time_days != null">
                        {{ selected.snapshot.summary.avg_completion_time_days.toFixed(1)
                        }}<span class="text-base font-normal text-muted-foreground"> days</span>
                      </template>
                      <template v-else>-</template>
                    </div>
                    <p class="mt-0.5 text-xs text-muted-foreground">To complete</p>
                  </div>
                </div>

                <!-- Top tags -->
                <div v-if="selected.snapshot.summary.top_tags?.length">
                  <p class="text-sm font-medium mb-2 flex items-center gap-1.5">
                    <IconTag class="size-4 text-muted-foreground" />
                    Top skills
                  </p>
                  <div class="flex flex-wrap gap-1.5">
                    <Badge
                      v-for="tag in selected.snapshot.summary.top_tags"
                      :key="tag"
                      variant="secondary"
                      class="text-xs"
                    >
                      #{{ tag }}
                    </Badge>
                  </div>
                </div>

                <!-- Career events -->
                <div v-if="selected.snapshot.career_events?.length">
                  <p class="text-sm font-medium mb-3 flex items-center gap-1.5">
                    <IconChartBar class="size-4 text-muted-foreground" />
                    Career events
                  </p>
                  <div class="space-y-3">
                    <div
                      v-for="event in selected.snapshot.career_events"
                      :key="event.id"
                      class="rounded-lg border border-border bg-card"
                    >
                      <!-- Event header -->
                      <div class="px-4 py-3 flex items-center justify-between gap-2">
                        <div class="min-w-0">
                          <p class="text-sm font-semibold line-clamp-2">{{ event.title }}</p>
                          <p class="text-xs text-muted-foreground">{{ event.organization }}</p>
                        </div>
                        <div class="flex items-center gap-2 shrink-0">
                          <Badge variant="outline" class="text-[11px]">{{ event.type_label }}</Badge>
                          <button
                            class="size-7 rounded-md flex items-center justify-center text-muted-foreground hover:text-foreground hover:bg-secondary transition-colors"
                            @click="toggleEvent(event.id)"
                          >
                            <IconChevronLeft
                              class="size-3.5 transition-transform duration-200"
                              :class="collapsedEvents.has(event.id) ? '-rotate-90' : 'rotate-90'"
                            />
                          </button>
                        </div>
                      </div>

                      <!-- Achievements list (CSS Grid collapse) -->
                      <div
                        class="grid transition-[grid-template-rows] duration-300 ease-in-out"
                        :style="{ gridTemplateRows: collapsedEvents.has(event.id) ? '0fr' : '1fr' }"
                      >
                        <div class="overflow-hidden min-h-0">
                          <div class="border-t border-border" />
                          <div v-if="event.achievements?.length" class="divide-y divide-border">
                            <div
                              v-for="ach in event.achievements"
                              :key="ach.id"
                              class="px-4 py-2.5 flex items-start gap-2"
                            >
                              <IconTrophy class="size-3.5 mt-0.5 shrink-0 text-muted-foreground/40" />
                              <div class="min-w-0 flex-1">
                                <p class="text-sm leading-snug">{{ ach.name }}</p>
                                <p v-if="ach.description" class="text-xs text-muted-foreground mt-1">
                                  {{ ach.description }}
                                </p>
                                <div class="flex flex-wrap gap-1 mt-2">
                                  <span
                                    v-for="tag in ach.tags"
                                    :key="tag"
                                    class="text-[10px] px-1 py-0.5 rounded bg-muted text-muted-foreground"
                                  >
                                    #{{ tag }}
                                  </span>
                                </div>
                              </div>
                              <span
                                v-if="ach.status === 'completed'"
                                class="shrink-0 text-[11px] text-emerald-400 flex items-center gap-0.5"
                              >
                                <IconCheck class="size-3" />Done
                              </span>
                            </div>
                          </div>
                          <div v-else class="px-4 py-3 text-xs text-muted-foreground italic">
                            No achievements in this period.
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                <!-- Unassigned -->
                <div v-if="selected.snapshot.unassigned?.length" class="rounded-lg border border-border bg-card">
                  <!-- Header -->
                  <div class="px-4 py-3 flex items-center justify-between gap-2">
                    <p class="text-sm font-semibold">Unassigned</p>
                    <button
                      class="size-7 rounded-md flex items-center justify-center text-muted-foreground hover:text-foreground hover:bg-secondary transition-colors"
                      @click="toggleEvent('unassigned')"
                    >
                      <IconChevronLeft
                        class="size-3.5 transition-transform duration-200"
                        :class="collapsedEvents.has('unassigned') ? '-rotate-90' : 'rotate-90'"
                      />
                    </button>
                  </div>

                  <!-- Achievements (CSS Grid collapse) -->
                  <div
                    class="grid transition-[grid-template-rows] duration-300 ease-in-out"
                    :style="{ gridTemplateRows: collapsedEvents.has('unassigned') ? '0fr' : '1fr' }"
                  >
                    <div class="overflow-hidden min-h-0">
                      <div class="border-t border-border" />
                      <div class="divide-y divide-border">
                        <div
                          v-for="ach in selected.snapshot.unassigned"
                          :key="ach.id"
                          class="px-4 py-2.5 flex items-start gap-2"
                        >
                          <IconTrophy class="size-3.5 mt-0.5 shrink-0 text-muted-foreground/40" />
                          <div class="min-w-0 flex-1">
                            <p class="text-sm leading-snug">{{ ach.name }}</p>
                            <p v-if="ach.description" class="text-xs text-muted-foreground mt-1">
                              {{ ach.description }}
                            </p>
                          </div>
                          <span
                            v-if="ach.status === 'completed'"
                            class="shrink-0 text-[11px] text-emerald-400 flex items-center gap-0.5"
                          >
                            <IconCheck class="size-3" />Done
                          </span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                <!-- Empty snapshot -->
                <div
                  v-if="!selected.snapshot.career_events?.length && !selected.snapshot.unassigned?.length"
                  class="flex flex-col items-center gap-2 py-12 text-muted-foreground text-center"
                >
                  <IconClock class="size-8" />
                  <p class="text-sm">No achievements found in this period.</p>
                </div>
              </template>
            </div>
          </ScrollArea>
        </div>
      </div>

      <!-- ── Create sheet ── -->
      <Sheet v-if="canGenerateReport" v-model:open="createOpen">
        <SheetContent side="right" class="w-full sm:max-w-md flex flex-col gap-0 p-0">
          <SheetHeader class="px-6 pt-6 pb-4 border-b border-border shrink-0">
            <SheetTitle>New Report</SheetTitle>
            <SheetDescription> Capture a snapshot of your achievements for a specific time period. </SheetDescription>
          </SheetHeader>

          <form class="flex flex-col flex-1 overflow-hidden" @submit.prevent="submitCreate">
            <ScrollArea class="flex-1 min-h-0">
              <div class="px-6 py-5 space-y-5">
                <QuotaBanner v-if="reportQuota && !reportQuota.is_unlimited" :quota="reportQuota" threshold="warning" />
                <!-- Title -->
                <div class="space-y-1.5">
                  <Label for="report-title">Title</Label>
                  <Input
                    id="report-title"
                    v-model="form.title"
                    placeholder="e.g. Q1 2025 Performance Review"
                    required
                    @input="presetTitle = null"
                  />
                </div>

                <!-- Date range -->
                <div class="space-y-1.5">
                  <Label>Period</Label>
                  <div class="grid grid-cols-2 gap-2">
                    <div class="space-y-1">
                      <span class="text-xs text-muted-foreground">Start</span>
                      <Popover>
                        <PopoverTrigger as-child>
                          <Button
                            variant="outline"
                            :class="cn('w-full justify-start text-left font-normal', !startDate && 'text-muted-foreground')"
                          >
                            <CalendarIcon class="mr-2 h-4 w-4" />
                            {{ startDate ? df.format(startDate.toDate(getLocalTimeZone())) : 'Pick a date' }}
                          </Button>
                        </PopoverTrigger>
                        <PopoverContent class="w-auto p-0" align="start">
                          <Calendar v-model="startDate" layout="month-and-year" />
                        </PopoverContent>
                      </Popover>
                    </div>
                    <div class="space-y-1">
                      <span class="text-xs text-muted-foreground">End</span>
                      <Popover>
                        <PopoverTrigger as-child>
                          <Button
                            variant="outline"
                            :class="cn('w-full justify-start text-left font-normal', !endDate && 'text-muted-foreground')"
                          >
                            <CalendarIcon class="mr-2 h-4 w-4" />
                            {{ endDate ? df.format(endDate.toDate(getLocalTimeZone())) : 'Pick a date' }}
                          </Button>
                        </PopoverTrigger>
                        <PopoverContent class="w-auto p-0" align="start">
                          <Calendar v-model="endDate" layout="month-and-year" />
                        </PopoverContent>
                      </Popover>
                    </div>
                  </div>
                </div>

                <p v-if="formError" class="text-sm text-destructive">{{ formError }}</p>

                <!-- Divider -->
                <div class="flex items-center gap-3">
                  <div class="flex-1 h-px bg-border" />
                  <span class="text-xs text-muted-foreground">or pick a range</span>
                  <div class="flex-1 h-px bg-border" />
                </div>

                <!-- Grouped presets -->
                <div class="space-y-4">
                  <div v-for="group in presetGroups" :key="group.group" class="space-y-1.5">
                    <p class="text-[11px] font-medium text-muted-foreground uppercase tracking-widest">
                      {{ group.group }}
                    </p>
                    <div class="grid grid-cols-2 gap-1.5">
                      <button
                        v-for="preset in group.items"
                        :key="preset.label"
                        type="button"
                        class="text-left px-3 py-2 rounded-lg border text-sm transition-colors"
                        :class="
                          activePreset === preset.label
                            ? 'bg-primary text-primary-foreground border-primary'
                            : 'border-border bg-card hover:bg-muted text-foreground'
                        "
                        @click="applyPreset(preset)"
                      >
                        <span class="font-medium text-sm">{{ preset.label }}</span>
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            </ScrollArea>

            <!-- Footer -->
            <div class="shrink-0 px-6 py-4 border-t border-border flex gap-2">
              <Button type="submit" class="flex-1" :disabled="saving || reportQuota?.is_exhausted">
                <IconLoader2 v-if="saving" class="size-4 animate-spin" />
                {{ saving ? 'Creating...' : reportQuota?.is_exhausted ? 'Limit reached' : 'Create Report' }}
              </Button>
              <Button type="button" variant="outline" @click="createOpen = false">Cancel</Button>
            </div>
          </form>
        </SheetContent>
      </Sheet>
    </SidebarInset>
  </SidebarProvider>
</template>
