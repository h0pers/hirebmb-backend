<script setup>
import { ref, reactive, computed, watch, nextTick, onMounted, onUnmounted } from 'vue'
import { useDebounceFn } from '@vueuse/core'
import draggable from 'vuedraggable'
import {
  IconSearch,
  IconDownload,
  IconAdjustments,
  IconTrophy,
  IconX,
  IconChevronLeft,
  IconPlus,
  IconCheck,
  IconClock,
  IconLoader2,
  IconDots,
  IconTrash,
  IconCalendar,
  IconUpload,
  IconTable,
  IconLayoutList,
  IconLock,
  IconPencil,
} from '@tabler/icons-vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import AppSidebar from '@/components/AppSidebar.vue'
import SiteHeader from '@/components/SiteHeader.vue'
import BulkTable from '@/components/BulkTable.vue'
import AchievementCard from '@/components/AchievementCard.vue'
import AchievementFormSheet from '@/components/AchievementFormSheet.vue'
import CvImportSheet from '@/components/CvImportSheet.vue'
import { CalendarDate } from '@internationalized/date'
import { ScrollArea } from '@/components/ui/scroll-area'
import { SidebarInset, SidebarProvider } from '@/components/ui/sidebar'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { RangeCalendar } from '@/components/ui/range-calendar'

import { useAchievementsStore } from '@/app/stores/achievements'
import { useTimelineStore } from '@/app/stores/timeline'
import { useAuthStore } from '@/app/stores/auth'
import { fmtDate, fmtDuration } from '@/app/lib/date.js'
import { EVENT_TYPES, EVENT_TYPE_ENTRIES } from '@/app/lib/eventTypes.js'
import { Feature } from '@/app/lib/features'

const store = useAchievementsStore()
const timeline = useTimelineStore()
const auth = useAuthStore()

const canCreateUnlimited = computed(() => auth.hasFeature(Feature.CREATE_ACHIEVEMENT_UNLIMITED))
const route = useRoute()
const router = useRouter()

const sectionsReady = ref(false)
let _bulkEpoch = 0

// ─── Bulk edit mode ───────────────────────────────────────────────────────────

const viewMode = ref(route.query.view === 'bulk' ? 'bulk' : 'feed')
const selectedIds = ref(new Set())
const batchLoading = ref(false)
const bulkReady = ref(false)
const bulkPage = ref(1)
const bulkTableRef = ref(null)

function clearSelection() {
  selectedIds.value = new Set()
  bulkTableRef.value?.clearSelection()
}

async function handleBulkPageChange(page) {
  bulkPage.value = page
  bulkReady.value = false
  const epoch = ++_bulkEpoch
  await store.fetchAll(currentFilters(), page)
  if (_bulkEpoch === epoch) bulkReady.value = true
}

watch(viewMode, async (mode) => {
  if (mode === 'bulk') {
    clearSelection()
    bulkReady.value = false
    bulkPage.value = 1
    const epoch = ++_bulkEpoch
    await store.fetchAll(currentFilters(), 1)
    if (_bulkEpoch === epoch) bulkReady.value = true
  } else {
    store.resetAllSections()
    sectionsReady.value = true  // sections reload lazily via observers
  }
})

async function openBulkEdit() {
  editingBulk.value = true
  editingAchievement.value = null
  sheetOpen.value = true
}

async function bulkAssignPosition(careerEventId) {
  batchLoading.value = true
  try {
    await store.batch(
      [...selectedIds.value].map((id) => ({ id, career_event: careerEventId })),
      [],
    )
    clearSelection()
  } finally {
    batchLoading.value = false
  }
}

async function bulkDelete() {
  batchLoading.value = true
  try {
    await store.batch([], [...selectedIds.value])
    clearSelection()
  } finally {
    batchLoading.value = false
  }
}

function currentFilters() {
  return {
    search: search.value,
    type: typeFilter.value,
    status: statusFilter.value,
    tags: tagsFilter.value,
    completionDateFrom: completionDateFrom.value,
    completionDateTo: completionDateTo.value,
  }
}

function toggleTag(slug) {
  tagsFilter.value = tagsFilter.value.includes(slug)
    ? tagsFilter.value.filter((t) => t !== slug)
    : [...tagsFilter.value, slug]
}

function toggleType(value) {
  typeFilter.value = typeFilter.value.includes(value)
    ? typeFilter.value.filter((t) => t !== value)
    : [...typeFilter.value, value]
}

function toggleStatus(value) {
  statusFilter.value = statusFilter.value.includes(value)
    ? statusFilter.value.filter((s) => s !== value)
    : [...statusFilter.value, value]
}

function clearFilters() {
  search.value = ''
  typeFilter.value = []
  statusFilter.value = []
  tagsFilter.value = []
  dateRange.value = undefined
  datePickerOpen.value = false
}

const sectionObservers = new Map()
const visibleSectionKeys = new Set()

function registerSectionObserver(el, key) {
  sectionObservers.get(key)?.disconnect()
  sectionObservers.delete(key)
  if (!el) {
    visibleSectionKeys.delete(key)
    return
  }
  const obs = new IntersectionObserver(
    ([entry]) => {
      if (entry.isIntersecting) {
        visibleSectionKeys.add(key)
        const s = store.sectionState[key]
        if (!s || s.page === 0) store.fetchSection(key, currentFilters())
      } else {
        visibleSectionKeys.delete(key)
      }
    },
    { rootMargin: '200px' },
  )
  obs.observe(el)
  sectionObservers.set(key, obs)
}

function reloadVisibleSections(filters) {
  for (const key of visibleSectionKeys) {
    store.fetchSection(key, filters)
  }
}

onMounted(async () => {
  const filters = currentFilters()
  if (viewMode.value === 'bulk') {
    await Promise.all([timeline.fetchAll(), store.fetchTags(), store.fetchStats(filters), store.fetchAll(filters, 1)])
    bulkReady.value = true
  } else {
    await Promise.all([timeline.fetchAll(), store.fetchTags(), store.fetchStats(filters)])
    sectionsReady.value = true  // sections load lazily as they enter viewport
  }
})

// ─── Filters & sort ───────────────────────────────────────────────────────────

const STATUS_OPTIONS = [
  { value: 'completed', label: 'Completed' },
  { value: 'in_progress', label: 'In Progress' },
  { value: 'draft', label: 'Draft' },
]

const asArray = (v) => (v == null ? [] : Array.isArray(v) ? v : [v])
const search = ref(route.query.search ?? '')
const typeFilter = ref(asArray(route.query.type))
const statusFilter = ref(asArray(route.query.status))
const tagsFilter = ref(asArray(route.query.tags))
const completionDateFrom = ref(route.query.from ?? '')
const completionDateTo = ref(route.query.to ?? '')
const mobileFiltersOpen = ref(false)

function parseCalendarDate(str) {
  if (!str) return undefined
  const [y, m, d] = str.split('-').map(Number)
  return new CalendarDate(y, m, d)
}

function fmtCalendarDate(d) {
  return `${d.year}-${String(d.month).padStart(2, '0')}-${String(d.day).padStart(2, '0')}`
}

const dateRange = ref(
  completionDateFrom.value || completionDateTo.value
    ? { start: parseCalendarDate(completionDateFrom.value), end: parseCalendarDate(completionDateTo.value) }
    : undefined,
)

const datePickerOpen = ref(false)

const dateRangeLabel = computed(() => {
  if (!completionDateFrom.value && !completionDateTo.value) return null
  const from = completionDateFrom.value ? fmtDate(completionDateFrom.value, '%b %-d, %Y') : '...'
  const to = completionDateTo.value ? fmtDate(completionDateTo.value, '%b %-d, %Y') : '...'
  return completionDateFrom.value === completionDateTo.value ? from : `${from} - ${to}`
})

watch(
  dateRange,
  (range) => {
    completionDateFrom.value = range?.start ? fmtCalendarDate(range.start) : ''
    completionDateTo.value = range?.end ? fmtCalendarDate(range.end) : ''
    if (range?.start && range?.end) datePickerOpen.value = false
  },
  { deep: true },
)

const typeOptions = [
  { value: 'skill', label: 'Skill' },
  { value: 'project', label: 'Project' },
  { value: 'cert', label: 'Certification' },
  { value: 'event', label: 'Community & Events' },
  { value: 'milestone', label: 'Milestone' },
  { value: 'other', label: 'Other' },
]

// ─── Summary stats (from /achievements/stats/ — reflects current filters) ─────

const stats = computed(() => store.stats ?? { total: 0, completed: 0, in_progress: 0, draft: 0 })

// ─── Drag-and-drop ────────────────────────────────────────────────────────────

const collapsedSections = reactive(new Set())

function toggleCollapse(key) {
  if (collapsedSections.has(key)) collapsedSections.delete(key)
  else collapsedSections.add(key)
}

const allSectionKeys = computed(() => [
  ...visibleEvents.value.map((e) => sectionKey(e.id)),
  ...(showUnassigned.value ? ['unassigned'] : []),
])

const allCollapsed = computed(
  () => allSectionKeys.value.length > 0 && allSectionKeys.value.every((k) => collapsedSections.has(k)),
)

function toggleCollapseAll() {
  if (allCollapsed.value) {
    allSectionKeys.value.forEach((k) => collapsedSections.delete(k))
  } else {
    allSectionKeys.value.forEach((k) => collapsedSections.add(k))
  }
}

const isDragging = ref(false)
const dragOverKey = ref(null)
const saving = ref(false)

const dragOverLabel = computed(() => {
  if (!dragOverKey.value || !isDragging.value) return null
  if (dragOverKey.value === 'unassigned') return 'Unassigned'
  return timeline.events.find((e) => String(e.id) === dragOverKey.value)?.title ?? null
})

function sectionKey(id) {
  return id == null ? 'unassigned' : String(id)
}

function sectionList(id) {
  const key = sectionKey(id)
  return store.sectionState[key]?.items ?? []
}

// ─── Load more / IntersectionObserver ────────────────────────────────────────

const sentinelObservers = new Map()

function registerSentinel(el, key) {
  sentinelObservers.get(key)?.disconnect()
  sentinelObservers.delete(key)
  if (!el) return
  const obs = new IntersectionObserver(
    ([entry]) => {
      if (entry.isIntersecting) store.loadMoreSection(key, currentFilters())
    },
    { rootMargin: '120px' },
  )
  obs.observe(el)
  sentinelObservers.set(key, obs)
}

onUnmounted(() => {
  sentinelObservers.forEach((obs) => obs.disconnect())
  sectionObservers.forEach((obs) => obs.disconnect())
})

// Re-fetch sections and stats when filters change
const debouncedFetch = useDebounceFn(async () => {
  const filters = currentFilters()
  store.fetchStats(filters)
  if (viewMode.value === 'feed') {
    store.resetAllSections()
    reloadVisibleSections(filters)
  } else if (viewMode.value === 'bulk') {
    bulkPage.value = 1
    const epoch = ++_bulkEpoch
    await store.fetchAll(filters, 1)
    if (_bulkEpoch === epoch) bulkReady.value = true
  }
}, 300)

watch([search, typeFilter, statusFilter, tagsFilter, completionDateFrom, completionDateTo], () => {
  if (viewMode.value !== 'feed') bulkReady.value = false
  debouncedFetch()
})

watch([search, typeFilter, statusFilter, tagsFilter, completionDateFrom, completionDateTo, viewMode], () => {
  const query = {}
  if (search.value) query.search = search.value
  if (typeFilter.value.length) query.type = typeFilter.value
  if (statusFilter.value.length) query.status = statusFilter.value
  if (tagsFilter.value.length) query.tags = tagsFilter.value
  if (completionDateFrom.value) query.from = completionDateFrom.value
  if (completionDateTo.value) query.to = completionDateTo.value
  if (viewMode.value === 'bulk') query.view = 'bulk'
  router.replace({ query })
})

const hasActiveFilters = computed(
  () =>
    search.value.trim() !== '' ||
    typeFilter.value.length > 0 ||
    statusFilter.value.length > 0 ||
    tagsFilter.value.length > 0 ||
    completionDateFrom.value !== '' ||
    completionDateTo.value !== '',
)

const activeFilterCount = computed(() => {
  let count = 0
  if (search.value.trim()) count++
  count += typeFilter.value.length
  count += statusFilter.value.length
  count += tagsFilter.value.length
  if (completionDateFrom.value || completionDateTo.value) count++
  return count
})

// With lazy loading: show sections that are unloaded (page=0), loading, or have items.
// Sections that have fully loaded with 0 results are hidden when filters are active.
const visibleEvents = computed(() => {
  if (!hasActiveFilters.value) return timeline.events
  return timeline.events.filter((e) => {
    const s = store.sectionState[sectionKey(e.id)]
    if (!s || s.page === 0 || s.loading) return true
    return s.items.length > 0
  })
})
const showUnassigned = computed(() => {
  if (!hasActiveFilters.value) return true
  const s = store.sectionState['unassigned']
  if (!s || s.page === 0 || s.loading) return true
  return s.items.length > 0
})

function onDragStart() {
  isDragging.value = true
}

function onDragEnd() {
  isDragging.value = false
  dragOverKey.value = null
}

function onDragMove(evt) {
  dragOverKey.value = evt.to?.dataset?.sectionId ?? null
  return true
}

async function onSectionChange(targetId, { added, moved }) {
  const key = sectionKey(targetId)
  saving.value = true
  try {
    if (added) {
      const careerEventId = targetId == null ? null : Number(targetId)
      await store.update(added.element.id, { career_event: careerEventId })
    }
    if (added || moved) {
      const ids = sectionList(targetId).map((a) => a.id)
      await store.reorder(key, ids)
    }
  } catch {
    store.resetAllSections()
    reloadVisibleSections(currentFilters())
  } finally {
    saving.value = false
  }
}

const dndOptions = {
  group: { name: 'wins', pull: true, put: true },
  sort: true,
  animation: 150,
  delay: 200,
  delayOnTouchOnly: true,

  forceFallback: false,
  emptyInsertThreshold: 50,
  ghostClass: 'dnd-ghost',
  chosenClass: 'dnd-chosen',
  dragClass: 'dnd-drag',
}

async function onRemoveEvent(eventId) {
  await timeline.remove(eventId)
  store.resetAllSections()
  reloadVisibleSections(currentFilters())
}

// ─── Inline career event editing ─────────────────────────────────────────────

const editState = reactive({ eventId: null, field: null, value: '' })

function isEditing(eventId, field) {
  return editState.eventId === eventId && editState.field === field
}

function startEdit(eventId, field, currentValue) {
  editState.eventId = eventId
  editState.field = field
  editState.value = currentValue ?? ''
}

function resetEditState() {
  editState.eventId = null
  editState.field = null
  editState.value = ''
}

async function commitEdit(eventId, field) {
  const { value } = editState
  resetEditState()

  const event = timeline.events.find((e) => e.id === eventId)
  if (!event) return
  if (field === 'title' && !value.trim()) return
  if (field === 'start_date' && !value) return
  if (value === (event[field] ?? '')) return

  await timeline.update(eventId, { [field]: value || null })
}

function cancelEdit() {
  resetEditState()
}

async function changeEventType(eventId, newType) {
  await timeline.update(eventId, { type: newType })
}

// ─── Inline new career event ──────────────────────────────────────────────────

const newEventDraft = ref(null)
const newEventError = ref('')
const newEventCreating = ref(false)
const newTitleInput = ref(null)

async function startNewEvent() {
  newEventDraft.value = { title: '', organization: '', type: 'job', start_date: '', end_date: '' }
  newEventError.value = ''
  await nextTick()
  newTitleInput.value?.focus()
}

function cancelNewEvent() {
  newEventDraft.value = null
  newEventError.value = ''
}

async function commitNewEvent() {
  newEventError.value = ''
  const draft = newEventDraft.value
  if (!draft) return
  if (!draft.title.trim()) {
    newEventError.value = 'Title is required.'
    return
  }
  if (!draft.start_date) {
    newEventError.value = 'Start date is required.'
    return
  }
  newEventCreating.value = true
  try {
    await timeline.create({
      title: draft.title.trim(),
      organization: draft.organization.trim(),
      type: draft.type,
      start_date: draft.start_date,
      end_date: draft.end_date || null,
    })
    newEventDraft.value = null
  } catch (e) {
    newEventError.value = e.data?.detail ?? e.data?.non_field_errors?.[0] ?? 'Failed to create position.'
  } finally {
    newEventCreating.value = false
  }
}

// ─── Achievement form ─────────────────────────────────────────────────────────

const sheetOpen = ref(false)
const editingAchievement = ref(null)
const editingBulk = ref(false)
const defaultCareerEventId = ref(null)
const cvImportOpen = ref(false)

async function onCvImported() {
  const filters = currentFilters()
  await Promise.all([timeline.fetchAll(), store.fetchTags(), store.fetchStats(filters)])
  store.resetAllSections()
  reloadVisibleSections(filters)
}

function openNew(careerEventId = null) {
  editingBulk.value = false
  editingAchievement.value = null
  defaultCareerEventId.value = careerEventId
  sheetOpen.value = true
}

function openNewFromMobile() {
  openNew()
  mobileFiltersOpen.value = false
}

function openEdit(achievement) {
  editingBulk.value = false
  editingAchievement.value = achievement
  defaultCareerEventId.value = null
  sheetOpen.value = true
}

async function handleSave(data) {
  if (editingBulk.value) {
    batchLoading.value = true
    try {
      await store.batch(
        [...selectedIds.value].map((id) => ({ id, ...data })),
        [],
      )
      clearSelection()
    } finally {
      batchLoading.value = false
    }
  } else if (data.id) {
    await store.update(data.id, data)
  } else {
    await store.create(data)
  }
  store.fetchStats(currentFilters())
  store.fetchTags()
}

async function handleDuplicate(achievement) {
  const { id: _id, created_at: _ca, updated_at: _ua, ...rest } = achievement
  await store.create({
    ...rest,
    name: rest.name + ' (copy)',
    completion_date: rest.status === 'completed' ? rest.completion_date : null,
  })
  store.fetchStats(currentFilters())
}

async function handleDelete(id) {
  await store.remove(id)
  store.fetchStats(currentFilters())
  store.fetchTags()
}
</script>

<template>
  <SidebarProvider>
    <AppSidebar />
    <SidebarInset>
      <SiteHeader title="Achievements" />

      <div class="flex h-[calc(100svh-var(--header-height))] overflow-hidden">
        <!-- ── Main column ─────────────────────────────────────────── -->
        <div class="flex-1 flex flex-col overflow-hidden min-w-0">
          <!-- Summary / view toggle bar -->
          <div
            class="flex items-center gap-3 px-5 py-3.5 border-b border-white/[0.06] shrink-0 text-xs text-muted-foreground overflow-hidden"
          >
            <span class="font-medium text-foreground shrink-0">{{ stats.total }} achievements</span>
            <!-- Desktop: full labels -->
            <span class="text-white/20 hidden sm:inline">·</span>
            <span class="hidden sm:inline-flex items-center gap-1 text-emerald-400 shrink-0">
              <IconCheck class="size-3" />{{ stats.completed }} done
            </span>
            <span v-if="stats.in_progress" class="text-white/20 hidden sm:inline">·</span>
            <span v-if="stats.in_progress" class="hidden sm:inline-flex items-center gap-1 text-blue-400 shrink-0">
              {{ stats.in_progress }} in progress
            </span>
            <span class="text-white/20 hidden sm:inline">·</span>
            <span class="hidden sm:inline-flex items-center gap-1 shrink-0">
              <IconClock class="size-3" />{{ stats.draft }} draft
            </span>
            <!-- Mobile: icon + number only -->
            <span class="inline-flex sm:hidden items-center gap-2">
              <span class="inline-flex items-center gap-1 text-emerald-400">
                <IconCheck class="size-3" />{{ stats.completed }}
              </span>
              <span v-if="stats.in_progress" class="inline-flex items-center gap-1 text-blue-400">
                <IconLoader2 class="size-3" />{{ stats.in_progress }}
              </span>
              <span class="inline-flex items-center gap-1"> <IconClock class="size-3" />{{ stats.draft }} </span>
            </span>
            <div class="ml-auto flex items-center gap-1.5 shrink-0">
              <button
                v-if="viewMode === 'feed' && allSectionKeys.length > 0"
                class="text-xs font-medium text-muted-foreground/60 hover:text-muted-foreground transition-colors hidden lg:block"
                @click="toggleCollapseAll"
              >
                {{ allCollapsed ? 'Expand all' : 'Collapse all' }}
              </button>
              <button
                class="size-7 rounded-md flex items-center justify-center text-muted-foreground hover:text-foreground hover:bg-secondary transition-colors"
                :title="viewMode === 'feed' ? 'Bulk edit' : 'Feed view'"
                @click="viewMode = viewMode === 'feed' ? 'bulk' : 'feed'"
              >
                <IconTable v-if="viewMode === 'feed'" class="size-4" />
                <IconLayoutList v-else class="size-4" />
              </button>
            </div>
          </div>

          <!-- Limit notice -->
          <div
            v-if="!canCreateUnlimited"
            class="flex items-center gap-2 px-5 py-2 border-b border-border/40 bg-amber-500/[0.03] shrink-0"
          >
            <IconLock class="size-3 text-amber-400/50 shrink-0" />
            <span class="text-xs text-muted-foreground/70">
              Free plan ·
              <span class="tabular-nums font-medium text-muted-foreground">{{ stats.total }}</span> / {{ store.FREE_LIMIT }} achievements
            </span>
            <RouterLink
              to="/billing"
              class="ml-auto text-xs font-medium text-amber-400/70 hover:text-amber-400 transition-colors"
            >
              Upgrade →
            </RouterLink>
          </div>

          <!-- Loading -->
          <div
            v-if="(viewMode === 'feed' && (timeline.loading || !sectionsReady)) || (viewMode === 'bulk' && !bulkReady)"
            class="flex-1 flex items-center justify-center"
          >
            <IconLoader2 class="size-6 animate-spin text-muted-foreground" />
          </div>

          <!-- Bulk table view -->
          <template v-else-if="viewMode === 'bulk'">
            <BulkTable
              ref="bulkTableRef"
              :items="store.items"
              :events="timeline.events"
              :has-filter="hasActiveFilters"
              :page="bulkPage"
              :total="store.totalCount"
              :page-size="store.BULK_PAGE_SIZE"
              @selection-change="selectedIds = $event"
              @edit="openEdit"
              @update:page="handleBulkPageChange"
            />
            <!-- Bulk action bar -->
            <Transition
              enter-active-class="transition-all duration-200"
              enter-from-class="opacity-0 translate-y-2"
              leave-active-class="transition-all duration-150"
              leave-to-class="opacity-0 translate-y-2"
            >
              <div
                v-if="selectedIds.size > 0"
                class="fixed bottom-4 sm:bottom-8 inset-x-4 sm:inset-x-auto sm:left-1/2 sm:-translate-x-1/2 z-50 flex items-center gap-1.5 px-3 py-2 rounded-xl bg-secondary border border-border text-xs shadow-lg overflow-x-auto"
              >
                <span class="text-muted-foreground font-medium px-1">{{ selectedIds.size }} selected</span>
                <div class="w-px h-4 bg-border mx-0.5" />
                <Button size="sm" variant="ghost" class="h-7 text-xs gap-1" :disabled="batchLoading" @click="openBulkEdit">
                  <IconPencil class="size-3" /> Edit
                </Button>
                <DropdownMenu>
                  <DropdownMenuTrigger as-child>
                    <Button size="sm" variant="ghost" class="h-7 text-xs" :disabled="batchLoading">
                      Assign position
                    </Button>
                  </DropdownMenuTrigger>
                  <DropdownMenuContent>
                    <DropdownMenuItem @click="bulkAssignPosition(null)">Unassigned</DropdownMenuItem>
                    <DropdownMenuItem v-for="e in timeline.events" :key="e.id" @click="bulkAssignPosition(e.id)">
                      {{ e.title }}
                    </DropdownMenuItem>
                  </DropdownMenuContent>
                </DropdownMenu>
                <div class="w-px h-4 bg-border mx-0.5" />
                <Button
                  size="sm"
                  variant="ghost"
                  class="h-7 text-xs text-destructive hover:text-destructive gap-1"
                  :disabled="batchLoading"
                  @click="bulkDelete"
                >
                  <IconLoader2 v-if="batchLoading" class="size-3 animate-spin" />
                  <IconTrash v-else class="size-3" />
                  Delete
                </Button>
                <button
                  class="ml-1 text-muted-foreground hover:text-foreground transition-colors"
                  @click="clearSelection"
                >
                  <IconX class="size-3.5" />
                </button>
              </div>
            </Transition>
          </template>

          <template v-else>
            <!-- ── Grouped ────────────────────────────────────────── -->
            <ScrollArea class="flex-1 min-h-0">
              <div class="max-w-2xl mx-auto px-4 pt-5 pb-24 lg:pb-8 flex flex-col gap-8">
                <!-- Add position CTA / inline draft form -->
                <button
                  v-if="!newEventDraft"
                  class="flex items-center gap-2 text-sm text-muted-foreground/40 hover:text-muted-foreground transition-colors py-1 group/add"
                  @click="startNewEvent"
                >
                  <span
                    class="size-8 rounded-lg border border-dashed border-border/40 group-hover/add:border-border flex items-center justify-center transition-colors shrink-0"
                  >
                    <IconPlus class="size-4" />
                  </span>
                  Add career position
                </button>

                <!-- New event draft -->
                <div v-if="newEventDraft" class="flex items-start gap-3">
                  <DropdownMenu>
                    <DropdownMenuTrigger as-child>
                      <button
                        class="mt-1 size-8 rounded-lg border-2 border-primary/40 flex items-center justify-center shrink-0 hover:border-primary/60 transition-colors"
                      >
                        <component
                          :is="EVENT_TYPES[newEventDraft.type]?.icon"
                          class="size-4"
                          :class="EVENT_TYPES[newEventDraft.type]?.color"
                        />
                      </button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="start" class="w-44">
                      <DropdownMenuItem
                        v-for="[key, cfg] in EVENT_TYPE_ENTRIES"
                        :key="key"
                        @click="newEventDraft.type = key"
                      >
                        <component :is="cfg.icon" class="size-4 mr-2" :class="cfg.color" />{{ cfg.label }}
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>

                  <div
                    class="flex-1 rounded-xl border border-primary/30 bg-secondary/30 px-4 pt-3 pb-4 flex flex-col gap-3"
                  >
                    <input
                      ref="newTitleInput"
                      v-model="newEventDraft.title"
                      placeholder="Role or position title"
                      class="bg-transparent text-sm font-semibold outline-none placeholder:text-muted-foreground/40 w-full"
                      @keydown.enter="commitNewEvent"
                      @keydown.escape="cancelNewEvent"
                    />
                    <input
                      v-model="newEventDraft.organization"
                      placeholder="Organization (optional)"
                      class="bg-transparent text-sm text-muted-foreground outline-none placeholder:text-muted-foreground/30 w-full"
                      @keydown.enter="commitNewEvent"
                      @keydown.escape="cancelNewEvent"
                    />
                    <div class="flex items-center gap-3 text-xs text-muted-foreground flex-wrap">
                      <label class="flex items-center gap-1.5">
                        From
                        <input
                          v-model="newEventDraft.start_date"
                          type="date"
                          class="bg-transparent outline-none text-foreground border-b border-border hover:border-muted-foreground transition-colors"
                        />
                      </label>
                      <label class="flex items-center gap-1.5">
                        To
                        <input
                          v-model="newEventDraft.end_date"
                          type="date"
                          class="bg-transparent outline-none text-foreground border-b border-border hover:border-muted-foreground transition-colors"
                        />
                      </label>
                      <span class="text-muted-foreground/40">(blank = current)</span>
                    </div>
                    <p v-if="newEventError" class="text-xs text-destructive">{{ newEventError }}</p>
                    <div class="flex items-center gap-2 mt-1">
                      <Button size="sm" :disabled="newEventCreating" @click="commitNewEvent">
                        <IconLoader2 v-if="newEventCreating" class="size-3.5 animate-spin" />
                        Save position
                      </Button>
                      <Button size="sm" variant="ghost" @click="cancelNewEvent">Cancel</Button>
                    </div>
                  </div>
                </div>

                <!-- Drag hint (shown while dragging) -->
                <Transition
                  enter-active-class="transition-all duration-200"
                  enter-from-class="opacity-0 translate-y-2"
                  leave-active-class="transition-all duration-150"
                  leave-to-class="opacity-0 translate-y-2"
                >
                  <div
                    v-if="isDragging"
                    class="fixed bottom-8 left-1/2 -translate-x-1/2 z-50 px-4 py-2 rounded-full bg-secondary border border-border text-xs shadow-lg pointer-events-none flex items-center gap-2"
                  >
                    <template v-if="dragOverLabel">
                      <span class="text-muted-foreground">Drop to move to</span>
                      <span class="font-medium text-foreground truncate max-w-40">{{ dragOverLabel }}</span>
                    </template>
                    <span v-else class="text-muted-foreground">Drag onto a career position to reassign</span>
                  </div>
                </Transition>

                <!-- Career event sections -->
                <div
                  v-for="event in visibleEvents"
                  :key="event.id"
                  :ref="(el) => registerSectionObserver(el, sectionKey(event.id))"
                  class="relative flex flex-col rounded-xl border border-border/50 bg-secondary/10 overflow-hidden transition-all duration-200"
                  :class="
                    isDragging && dragOverKey === sectionKey(event.id)
                      ? '!border-primary/40 bg-primary/[0.06] ring-2 ring-primary/20 shadow-lg shadow-primary/5'
                      : ''
                  "
                >
                  <!-- Left accent bar -->
                  <div
                    class="absolute left-0 inset-y-0 w-[3px] transition-opacity duration-200"
                    :class="[
                      EVENT_TYPES[event.type]?.dot ?? 'bg-gray-400',
                      collapsedSections.has(sectionKey(event.id)) ? 'opacity-40' : 'opacity-100',
                    ]"
                  />

                  <!-- Section header -->
                  <div class="flex flex-col group/row px-4 pt-4 pb-3 gap-2">
                    <!-- Top row: icon + title/org + actions -->
                    <div class="flex items-start gap-3">
                      <!-- Type icon - click to change -->
                      <DropdownMenu>
                        <DropdownMenuTrigger as-child>
                          <button
                            class="size-8 rounded-lg border border-border flex items-center justify-center shrink-0 hover:border-muted-foreground/40 transition-colors"
                            title="Change type"
                          >
                            <component
                              :is="EVENT_TYPES[event.type]?.icon ?? IconDots"
                              class="size-4"
                              :class="EVENT_TYPES[event.type]?.color"
                            />
                          </button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="start" class="w-44">
                          <DropdownMenuItem
                            v-for="[key, cfg] in EVENT_TYPE_ENTRIES"
                            :key="key"
                            @click="changeEventType(event.id, key)"
                          >
                            <component :is="cfg.icon" class="size-4 mr-2" :class="cfg.color" />
                            {{ cfg.label }}
                          </DropdownMenuItem>
                        </DropdownMenuContent>
                      </DropdownMenu>

                      <!-- Editable fields -->
                      <div class="flex-1 min-w-0">
                        <!-- Title -->
                        <div class="flex items-center gap-2 flex-wrap min-h-[1.5rem]">
                          <input
                            v-if="isEditing(event.id, 'title')"
                            v-model="editState.value"
                            autofocus
                            class="font-semibold text-sm bg-transparent outline-none border-b border-primary w-full max-w-xs pb-0.5"
                            @blur="commitEdit(event.id, 'title')"
                            @keydown.enter.prevent="commitEdit(event.id, 'title')"
                            @keydown.escape.prevent="cancelEdit"
                          />
                          <span
                            v-else
                            class="font-semibold text-sm cursor-text rounded px-1 -mx-1 hover:bg-white/[0.06] active:bg-white/[0.06] transition-colors"
                            @click="startEdit(event.id, 'title', event.title)"
                            >{{ event.title }}</span
                          >
                          <span
                            v-if="event.is_current && !isEditing(event.id, 'title')"
                            class="text-[10px] font-medium px-1.5 py-0.5 rounded-full bg-emerald-400/10 text-emerald-400 border border-emerald-400/20 shrink-0"
                            >Current</span
                          >
                        </div>
                        <!-- Organization -->
                        <div class="mt-0.5">
                          <input
                            v-if="isEditing(event.id, 'organization')"
                            v-model="editState.value"
                            autofocus
                            placeholder="Organization..."
                            class="text-sm text-muted-foreground bg-transparent outline-none border-b border-primary/50 w-full max-w-xs pb-0.5"
                            @blur="commitEdit(event.id, 'organization')"
                            @keydown.enter.prevent="commitEdit(event.id, 'organization')"
                            @keydown.escape.prevent="cancelEdit"
                          />
                          <span
                            v-else
                            class="text-sm cursor-text rounded px-1 -mx-1 hover:bg-white/[0.06] active:bg-white/[0.06] transition-colors"
                            :class="event.organization ? 'text-muted-foreground' : 'text-muted-foreground/30 italic'"
                            @click="startEdit(event.id, 'organization', event.organization ?? '')"
                            >{{ event.organization || 'Add organization…' }}</span
                          >
                        </div>
                      </div>

                      <!-- Actions -->
                      <div class="flex items-center gap-1 shrink-0">
                        <Button size="sm" variant="ghost" class="h-7 px-2 text-xs gap-1" @click="openNew(event.id)">
                          <IconPlus class="size-3.5" /><span class="hidden sm:inline">Log win</span>
                        </Button>
                        <DropdownMenu>
                          <DropdownMenuTrigger as-child>
                            <button
                              class="size-7 rounded-md flex items-center justify-center text-muted-foreground hover:text-foreground hover:bg-secondary transition-colors"
                            >
                              <IconDots class="size-4" />
                            </button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end" class="w-40">
                            <DropdownMenuItem
                              class="text-destructive focus:text-destructive"
                              @click="onRemoveEvent(event.id)"
                            >
                              <IconTrash class="size-4 mr-2" /> Delete position
                            </DropdownMenuItem>
                          </DropdownMenuContent>
                        </DropdownMenu>
                        <button
                          class="size-7 rounded-md flex items-center justify-center text-muted-foreground hover:text-foreground hover:bg-secondary transition-colors"
                          @click="toggleCollapse(sectionKey(event.id))"
                        >
                          <IconChevronLeft
                            class="size-3.5 transition-transform duration-200"
                            :class="collapsedSections.has(sectionKey(event.id)) ? '-rotate-90' : 'rotate-90'"
                          />
                        </button>
                      </div>
                    </div>

                    <!-- Dates — aligned under org, spans full width -->
                    <div class="flex items-center gap-1.5 text-xs text-muted-foreground pl-11">
                      <IconCalendar class="size-3 shrink-0" />
                      <input
                        v-if="isEditing(event.id, 'start_date')"
                        v-model="editState.value"
                        autofocus
                        type="date"
                        class="bg-transparent outline-none border-b border-primary/50 text-foreground text-xs"
                        @blur="commitEdit(event.id, 'start_date')"
                        @keydown.escape.prevent="cancelEdit"
                      />
                      <span
                        v-else
                        class="cursor-pointer hover:text-foreground active:text-foreground transition-colors shrink-0"
                        @click="startEdit(event.id, 'start_date', event.start_date)"
                        >{{ fmtDate(event.start_date) }}</span
                      >
                      <span class="text-muted-foreground/40">–</span>
                      <input
                        v-if="isEditing(event.id, 'end_date')"
                        v-model="editState.value"
                        autofocus
                        type="date"
                        class="bg-transparent outline-none border-b border-primary/50 text-foreground text-xs"
                        @blur="commitEdit(event.id, 'end_date')"
                        @keydown.escape.prevent="cancelEdit"
                      />
                      <span
                        v-else
                        class="cursor-pointer hover:text-foreground active:text-foreground transition-colors shrink-0"
                        :class="event.is_current ? 'text-emerald-400/80' : ''"
                        @click="startEdit(event.id, 'end_date', event.end_date ?? '')"
                        >{{ fmtDate(event.end_date) }}</span
                      >
                      <span class="text-muted-foreground/30">·</span>
                      <span class="text-muted-foreground/50">{{ fmtDuration(event.start_date, event.end_date) }}</span>
                    </div>
                  </div>

                  <!-- Droppable achievement list (CSS Grid collapse) -->
                  <div
                    class="grid transition-[grid-template-rows] duration-300 ease-in-out"
                    :style="{ gridTemplateRows: collapsedSections.has(sectionKey(event.id)) ? '0fr' : '1fr' }"
                  >
                    <div class="overflow-hidden min-h-0">
                      <div class="border-t border-border/40" />
                      <div class="px-4 py-3">
                        <draggable
                          :list="sectionList(event.id)"
                          item-key="id"
                          v-bind="dndOptions"
                          :move="onDragMove"
                          :data-section-id="sectionKey(event.id)"
                          class="flex flex-col gap-3 rounded-lg transition-all duration-150"
                          :class="
                            isDragging && dragOverKey === sectionKey(event.id)
                              ? 'min-h-20'
                              : sectionList(event.id).length
                                ? 'min-h-10'
                                : ''
                          "
                          @start="onDragStart"
                          @end="onDragEnd"
                          @change="onSectionChange(event.id, $event)"
                        >
                          <template #item="{ element }">
                            <AchievementCard
                              :achievement="element"
                              variant="nested"
                              @edit="openEdit"
                              @duplicate="handleDuplicate"
                              @delete="handleDelete"
                            />
                          </template>
                        </draggable>

                        <!-- First-load spinner -->
                        <div
                          v-if="store.sectionState[sectionKey(event.id)]?.loading && !sectionList(event.id).length"
                          class="py-4 flex justify-center"
                        >
                          <IconLoader2 class="size-3.5 animate-spin text-muted-foreground/40" />
                        </div>

                        <!-- Load-more sentinel (only when items exist and more are available) -->
                        <div
                          v-if="sectionList(event.id).length && store.sectionState[sectionKey(event.id)]?.hasMore"
                          :ref="(el) => registerSentinel(el, sectionKey(event.id))"
                          class="h-6 flex items-center mt-1"
                        >
                          <IconLoader2
                            v-if="store.sectionState[sectionKey(event.id)]?.loading"
                            class="size-3.5 animate-spin text-muted-foreground/40"
                          />
                        </div>

                        <!-- Empty section placeholder (only after section has loaded) -->
                        <div
                          v-if="!sectionList(event.id).length && (store.sectionState[sectionKey(event.id)]?.page ?? 0) > 0 && !store.sectionState[sectionKey(event.id)]?.loading && !hasActiveFilters && !isDragging"
                          class="flex items-center justify-between py-2.5 px-3 rounded-lg border border-dashed border-border/60 text-sm text-muted-foreground/60"
                        >
                          <span>No wins logged for this role yet.</span>
                          <button
                            class="text-xs text-muted-foreground hover:text-foreground transition-colors flex items-center gap-1"
                            @click="openNew(event.id)"
                          >
                            <IconPlus class="size-3.5" /> Log one
                          </button>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                <!-- Unassigned section (card style matching career events) -->
                <div
                  v-if="showUnassigned"
                  :ref="(el) => registerSectionObserver(el, 'unassigned')"
                  class="relative flex flex-col rounded-xl border border-border/50 bg-secondary/10 overflow-hidden transition-all duration-200"
                  :class="
                    isDragging && dragOverKey === 'unassigned'
                      ? '!border-primary/40 bg-primary/[0.06] ring-2 ring-primary/20 shadow-lg shadow-primary/5'
                      : ''
                  "
                >
                  <!-- Left accent bar (gray for unassigned) -->
                  <div
                    class="absolute left-0 inset-y-0 w-[3px] bg-gray-400 transition-opacity duration-200"
                    :class="collapsedSections.has('unassigned') ? 'opacity-40' : 'opacity-100'"
                  />

                  <!-- Header -->
                  <div class="flex items-center gap-3 px-4 pt-4 pb-3">
                    <div
                      class="size-8 rounded-lg border border-dashed border-border/60 flex items-center justify-center shrink-0"
                    >
                      <IconTrophy class="size-4 text-muted-foreground/30" />
                    </div>
                    <div class="flex-1 min-w-0">
                      <span class="text-sm font-medium text-muted-foreground/70">Unassigned</span>
                      <p class="text-[11px] text-muted-foreground/40 mt-0.5">Drag a win here to unassign it</p>
                    </div>
                    <Button size="sm" variant="ghost" class="h-7 px-2 text-xs gap-1 shrink-0" @click="openNew(null)">
                      <IconPlus class="size-3.5" /> Log win
                    </Button>
                    <button
                      class="h-7 px-2 rounded-md flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground hover:bg-secondary transition-colors"
                      @click="toggleCollapse('unassigned')"
                    >
                      <IconChevronLeft
                        class="size-3.5 transition-transform duration-200"
                        :class="collapsedSections.has('unassigned') ? '-rotate-90' : 'rotate-90'"
                      />
                      {{ collapsedSections.has('unassigned') ? 'Show' : 'Hide' }}
                    </button>
                  </div>

                  <!-- Content (CSS Grid collapse) -->
                  <div
                    class="grid transition-[grid-template-rows] duration-300 ease-in-out"
                    :style="{ gridTemplateRows: collapsedSections.has('unassigned') ? '0fr' : '1fr' }"
                  >
                    <div class="overflow-hidden min-h-0">
                      <div class="border-t border-border/40" />
                      <div class="px-4 py-3">
                        <draggable
                          :list="sectionList(null)"
                          item-key="id"
                          v-bind="dndOptions"
                          :move="onDragMove"
                          data-section-id="unassigned"
                          class="flex flex-col gap-3 rounded-lg transition-all duration-150"
                          :class="isDragging && dragOverKey === 'unassigned' ? 'min-h-20' : 'min-h-10'"
                          @start="onDragStart"
                          @end="onDragEnd"
                          @change="onSectionChange(null, $event)"
                        >
                          <template #item="{ element }">
                            <AchievementCard
                              :achievement="element"
                              variant="nested"
                              @edit="openEdit"
                              @duplicate="handleDuplicate"
                              @delete="handleDelete"
                            />
                          </template>
                        </draggable>

                        <!-- First-load spinner -->
                        <div
                          v-if="store.sectionState['unassigned']?.loading && !sectionList(null).length"
                          class="py-4 flex justify-center"
                        >
                          <IconLoader2 class="size-3.5 animate-spin text-muted-foreground/40" />
                        </div>

                        <!-- Load-more sentinel -->
                        <div
                          v-if="sectionList(null).length && store.sectionState['unassigned']?.hasMore"
                          :ref="(el) => registerSentinel(el, 'unassigned')"
                          class="h-6 flex items-center mt-1"
                        >
                          <IconLoader2
                            v-if="store.sectionState['unassigned']?.loading"
                            class="size-3.5 animate-spin text-muted-foreground/40"
                          />
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </ScrollArea>
          </template>
        </div>

        <!-- ── Filter panel ────────────────────────────────────────── -->
        <div
          class="w-72 shrink-0 border-l border-border bg-card/30 flex-col hidden lg:flex"
        >
          <div class="p-4 border-b border-border flex flex-col gap-3">
            <div class="flex items-center justify-between">
              <span class="text-sm font-medium">Achievements</span>
              <span class="text-xs text-muted-foreground bg-secondary rounded-full px-2 py-0.5 font-mono">
                {{ stats.total }}
              </span>
            </div>
            <Button size="sm" class="w-full gap-1.5" @click="openNew()"> <IconPlus class="size-4" /> Log win </Button>
            <Button size="sm" variant="outline" class="w-full gap-1.5" @click="cvImportOpen = true">
              <IconUpload class="size-4" /> Import CV
            </Button>
          </div>
          <ScrollArea class="flex-1 min-h-0">
            <div class="p-4 flex flex-col gap-4">
              <div class="relative">
                <IconSearch
                  class="absolute left-2.5 top-1/2 -translate-y-1/2 size-4 text-muted-foreground pointer-events-none"
                />
                <Input v-model="search" placeholder="Search achievements..." class="pl-8" />
              </div>
              <div class="flex flex-col gap-2">
                <span class="text-xs font-medium text-muted-foreground uppercase tracking-widest">Completion date</span>
                <Popover v-model:open="datePickerOpen">
                  <PopoverTrigger as-child>
                    <button
                      class="flex items-center gap-2 w-full px-3 py-2 rounded-md border text-sm transition-colors text-left"
                      :class="dateRangeLabel ? 'border-primary/40 text-foreground bg-primary/5' : 'border-border text-muted-foreground hover:border-muted-foreground/40'"
                    >
                      <IconCalendar class="size-3.5 shrink-0" />
                      <span class="flex-1 truncate text-xs">{{ dateRangeLabel ?? 'Pick date range…' }}</span>
                      <IconX
                        v-if="dateRangeLabel"
                        class="size-3.5 shrink-0 text-muted-foreground hover:text-foreground"
                        @click.stop="dateRange = undefined"
                      />
                    </button>
                  </PopoverTrigger>
                  <PopoverContent side="left" align="start" class="w-auto p-2">
                    <RangeCalendar v-model="dateRange" />
                  </PopoverContent>
                </Popover>
              </div>
              <div class="flex flex-col gap-2">
                <span class="text-xs font-medium text-muted-foreground uppercase tracking-widest">Type</span>
                <div class="flex flex-wrap gap-1.5">
                  <button
                    v-for="opt in typeOptions"
                    :key="opt.value"
                    class="px-2.5 py-1.5 rounded-full text-xs font-medium border transition-colors cursor-pointer"
                    :class="
                      typeFilter.includes(opt.value)
                        ? 'bg-primary text-primary-foreground border-primary'
                        : 'bg-secondary text-secondary-foreground border-transparent hover:bg-secondary/80'
                    "
                    @click="toggleType(opt.value)"
                  >
                    {{ opt.label }}
                  </button>
                </div>
              </div>
              <div class="flex flex-col gap-2">
                <span class="text-xs font-medium text-muted-foreground uppercase tracking-widest">Status</span>
                <div class="flex flex-wrap gap-1.5">
                  <button
                    v-for="s in STATUS_OPTIONS"
                    :key="s.value"
                    class="px-2.5 py-1.5 rounded-full text-xs font-medium border transition-colors cursor-pointer"
                    :class="
                      statusFilter.includes(s.value)
                        ? 'bg-primary text-primary-foreground border-primary'
                        : 'bg-secondary text-secondary-foreground border-transparent hover:bg-secondary/80'
                    "
                    @click="toggleStatus(s.value)"
                  >
                    {{ s.label }}
                  </button>
                </div>
              </div>
              <div v-if="store.availableTags.length" class="flex flex-col gap-2">
                <span class="text-xs font-medium text-muted-foreground uppercase tracking-widest">Tags</span>
                <div class="flex flex-wrap gap-1.5">
                  <button
                    v-for="tag in store.availableTags"
                    :key="tag.slug"
                    class="px-2.5 py-1.5 rounded-full text-xs font-medium border transition-colors cursor-pointer"
                    :class="
                      tagsFilter.includes(tag.slug)
                        ? 'bg-primary text-primary-foreground border-primary'
                        : 'bg-secondary text-secondary-foreground border-transparent hover:bg-secondary/80'
                    "
                    @click="toggleTag(tag.slug)"
                  >
                    {{ tag.name }}
                  </button>
                </div>
              </div>
            </div>
          </ScrollArea>
          <div class="p-4 border-t border-border mt-auto flex flex-col gap-2">
            <Button v-if="hasActiveFilters" variant="destructive" size="sm" class="w-full gap-2" @click="clearFilters">
              <IconX class="size-4" /> Clear filters
            </Button>
            <Button variant="outline" size="sm" class="w-full gap-2" as-child>
              <RouterLink to="/reports"><IconDownload class="size-4" /> Export PDF</RouterLink>
            </Button>
          </div>
        </div>
      </div>

      <!-- Mobile FABs -->
      <div class="fixed bottom-6 right-4 z-50 lg:hidden flex items-center gap-2">
        <button
          class="h-11 px-4 rounded-full bg-primary text-primary-foreground shadow-lg flex items-center gap-2 text-sm font-medium"
          @click="openNewFromMobile"
        >
          <IconPlus class="size-4" /> Log win
        </button>
        <button
          class="relative size-11 rounded-full bg-card border border-border shadow-lg flex items-center justify-center text-muted-foreground hover:text-foreground transition-colors"
          @click="mobileFiltersOpen = !mobileFiltersOpen"
        >
          <IconX v-if="mobileFiltersOpen" class="size-5" />
          <IconAdjustments v-else class="size-5" />
          <span
            v-if="activeFilterCount > 0 && !mobileFiltersOpen"
            class="absolute -top-1 -right-1 size-4 rounded-full bg-primary text-primary-foreground text-[10px] font-bold flex items-center justify-center"
          >
            {{ activeFilterCount }}
          </span>
        </button>
      </div>

      <!-- Mobile filter backdrop -->
      <Transition
        enter-active-class="transition-opacity duration-200"
        enter-from-class="opacity-0"
        leave-active-class="transition-opacity duration-200"
        leave-to-class="opacity-0"
      >
        <div
          v-if="mobileFiltersOpen"
          class="fixed inset-0 z-40 bg-black/50 lg:hidden"
          @click="mobileFiltersOpen = false"
        />
      </Transition>

      <!-- Mobile filter bottom sheet -->
      <Transition
        enter-active-class="transition-transform duration-300 ease-out"
        enter-from-class="translate-y-full"
        leave-active-class="transition-transform duration-200 ease-in"
        leave-to-class="translate-y-full"
      >
        <div
          v-if="mobileFiltersOpen"
          class="fixed inset-x-0 bottom-0 z-50 bg-card border-t border-border rounded-t-2xl flex flex-col lg:hidden max-h-[80svh]"
        >
          <!-- drag handle -->
          <div class="flex justify-center pt-3 pb-1 shrink-0">
            <div class="w-10 h-1 rounded-full bg-border" />
          </div>
          <div class="px-4 pb-3 border-b border-border flex items-center justify-between shrink-0">
            <span class="text-sm font-medium">Filters</span>
            <button
              class="text-muted-foreground hover:text-foreground transition-colors"
              @click="mobileFiltersOpen = false"
            >
              <IconX class="size-4" />
            </button>
          </div>
          <ScrollArea class="flex-1 min-h-0">
            <div class="p-4 flex flex-col gap-4 pb-[env(safe-area-inset-bottom,1rem)]">
              <div class="relative">
                <IconSearch
                  class="absolute left-2.5 top-1/2 -translate-y-1/2 size-4 text-muted-foreground pointer-events-none"
                />
                <Input v-model="search" placeholder="Search achievements..." class="pl-8" />
              </div>
              <div class="flex flex-col gap-2">
                <span class="text-xs font-medium text-muted-foreground uppercase tracking-widest">Completion date</span>
                <button
                  class="flex items-center gap-2 w-full px-3 py-2 rounded-md border text-sm transition-colors text-left"
                  :class="dateRangeLabel ? 'border-primary/40 text-foreground bg-primary/5' : 'border-border text-muted-foreground hover:border-muted-foreground/40'"
                  @click="datePickerOpen = !datePickerOpen"
                >
                  <IconCalendar class="size-3.5 shrink-0" />
                  <span class="flex-1 truncate text-xs">{{ dateRangeLabel ?? 'Pick date range…' }}</span>
                  <IconX
                    v-if="dateRangeLabel"
                    class="size-3.5 shrink-0 text-muted-foreground hover:text-foreground"
                    @click.stop="dateRange = undefined; datePickerOpen = false"
                  />
                </button>
                <RangeCalendar v-if="datePickerOpen" v-model="dateRange" class="w-full" />
              </div>
              <div class="flex flex-col gap-2">
                <span class="text-xs font-medium text-muted-foreground uppercase tracking-widest">Type</span>
                <div class="flex flex-wrap gap-1.5">
                  <button
                    v-for="opt in typeOptions"
                    :key="opt.value"
                    class="px-2.5 py-1.5 rounded-full text-xs font-medium border transition-colors cursor-pointer"
                    :class="
                      typeFilter.includes(opt.value)
                        ? 'bg-primary text-primary-foreground border-primary'
                        : 'bg-secondary text-secondary-foreground border-transparent hover:bg-secondary/80'
                    "
                    @click="toggleType(opt.value)"
                  >
                    {{ opt.label }}
                  </button>
                </div>
              </div>
              <div class="flex flex-col gap-2">
                <span class="text-xs font-medium text-muted-foreground uppercase tracking-widest">Status</span>
                <div class="flex flex-wrap gap-1.5">
                  <button
                    v-for="s in STATUS_OPTIONS"
                    :key="s.value"
                    class="px-2.5 py-1.5 rounded-full text-xs font-medium border transition-colors cursor-pointer"
                    :class="
                      statusFilter.includes(s.value)
                        ? 'bg-primary text-primary-foreground border-primary'
                        : 'bg-secondary text-secondary-foreground border-transparent hover:bg-secondary/80'
                    "
                    @click="toggleStatus(s.value)"
                  >
                    {{ s.label }}
                  </button>
                </div>
              </div>
              <div v-if="store.availableTags.length" class="flex flex-col gap-2">
                <span class="text-xs font-medium text-muted-foreground uppercase tracking-widest">Tags</span>
                <div class="flex flex-wrap gap-1.5">
                  <button
                    v-for="tag in store.availableTags"
                    :key="tag.slug"
                    class="px-2.5 py-1.5 rounded-full text-xs font-medium border transition-colors cursor-pointer"
                    :class="
                      tagsFilter.includes(tag.slug)
                        ? 'bg-primary text-primary-foreground border-primary'
                        : 'bg-secondary text-secondary-foreground border-transparent hover:bg-secondary/80'
                    "
                    @click="toggleTag(tag.slug)"
                  >
                    {{ tag.name }}
                  </button>
                </div>
              </div>
            </div>
          </ScrollArea>
          <div class="p-4 border-t border-border flex flex-col gap-2 shrink-0">
            <Button v-if="hasActiveFilters" variant="destructive" size="sm" class="w-full gap-2" @click="clearFilters">
              <IconX class="size-4" /> Clear filters
            </Button>
            <Button size="sm" variant="outline" class="w-full gap-1.5" @click="cvImportOpen = true; mobileFiltersOpen = false">
              <IconUpload class="size-4" /> Import CV
            </Button>
            <Button variant="outline" size="sm" class="w-full gap-2" as-child>
              <RouterLink to="/reports"><IconDownload class="size-4" /> Export PDF</RouterLink>
            </Button>
          </div>
        </div>
      </Transition>

      <!-- Achievement form sheet -->
      <AchievementFormSheet
        :open="sheetOpen"
        :achievement="editingAchievement"
        :default-career-event-id="defaultCareerEventId"
        :bulk-mode="editingBulk"
        :bulk-count="selectedIds.size"
        @update:open="(val) => { sheetOpen = val; if (!val) editingBulk = false }"
        @save="handleSave"
      />
      <CvImportSheet v-model:open="cvImportOpen" @imported="onCvImported" />
    </SidebarInset>
  </SidebarProvider>
</template>
