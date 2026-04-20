<script setup>
import { ref, reactive, computed, watch, nextTick, onMounted, onUnmounted } from 'vue'
import draggable from 'vuedraggable'
import {
  IconSearch,
  IconDownload,
  IconAdjustments,
  IconTrophy,
  IconX,
  IconLayoutList,
  IconArrowsHorizontal,
  IconChevronLeft,
  IconChevronRight,
  IconTable,
  IconPlus,
  IconCheck,
  IconClock,
  IconLoader2,
  IconLock,
  IconListTree,
  IconDots,
  IconTrash,
  IconCalendar,
} from '@tabler/icons-vue'
import { RouterLink } from 'vue-router'
import AppSidebar from '@/components/AppSidebar.vue'
import SiteHeader from '@/components/SiteHeader.vue'
import AchievementCard from '@/components/AchievementCard.vue'
import AchievementFormSheet from '@/components/AchievementFormSheet.vue'
import DataTable from '@/components/DataTable.vue'
import { ScrollArea } from '@/components/ui/scroll-area'
import { SidebarInset, SidebarProvider } from '@/components/ui/sidebar'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'

import { useAchievementsStore } from '@/app/stores/achievements'
import { useTimelineStore } from '@/app/stores/timeline'
import { useAnalyticsStore } from '@/app/stores/analytics'
import { fmtDate, fmtDuration } from '@/app/lib/date.js'
import { EVENT_TYPES, EVENT_TYPE_ENTRIES } from '@/app/lib/eventTypes.js'

const store = useAchievementsStore()
const timeline = useTimelineStore()
const analytics = useAnalyticsStore()

const sectionsReady = ref(false)

function currentFilters() {
  return { search: search.value, type: typeFilter.value, status: statusFilter.value }
}

async function loadSections(filters = {}) {
  const keys = ['unassigned', ...timeline.events.map((e) => String(e.id))]
  await Promise.all(keys.map((key) => store.fetchSection(key, filters)))
  sectionsReady.value = true
}

onMounted(async () => {
  await Promise.all([timeline.fetchAll(), analytics.fetchOverview()])
  await loadSections()
})

// ─── Filters & sort ───────────────────────────────────────────────────────────

const STATUS_OPTIONS = [
  { value: 'All', label: 'All' },
  { value: 'completed', label: 'Completed' },
  { value: 'in_progress', label: 'In Progress' },
  { value: 'draft', label: 'Draft' },
]

const SORT_OPTIONS = [
  { value: 'newest', label: 'Newest first' },
  { value: 'oldest', label: 'Oldest first' },
  { value: 'az', label: 'A - Z' },
  { value: 'za', label: 'Z - A' },
  { value: 'type', label: 'By type' },
]

const search = ref('')
const typeFilter = ref('All')
const statusFilter = ref('All')
const sortBy = ref('newest')
const mobileFiltersOpen = ref(false)
const viewMode = ref('grouped')

// Flat views (feed/table/horizontal) load all achievements on first switch
watch(viewMode, (mode) => {
  if (mode !== 'grouped') store.fetchAll()
})

const typeOptions = [
  { value: 'All', label: 'All' },
  { value: 'skill', label: 'Skill' },
  { value: 'project', label: 'Project' },
  { value: 'cert', label: 'Certification' },
  { value: 'event', label: 'Community & Events' },
  { value: 'milestone', label: 'Milestone' },
  { value: 'other', label: 'Other' },
]

const filteredAchievements = computed(() => {
  let result = [...store.items]
  if (search.value.trim()) {
    const q = search.value.toLowerCase()
    result = result.filter((a) => a.name.toLowerCase().includes(q) || (a.description ?? '').toLowerCase().includes(q))
  }
  if (typeFilter.value !== 'All') result = result.filter((a) => a.type === typeFilter.value)
  if (statusFilter.value !== 'All') result = result.filter((a) => a.status === statusFilter.value)
  if (sortBy.value === 'newest') result.sort((a, b) => b.id - a.id)
  else if (sortBy.value === 'oldest') result.sort((a, b) => a.id - b.id)
  else if (sortBy.value === 'az') result.sort((a, b) => a.name.localeCompare(b.name))
  else if (sortBy.value === 'za') result.sort((a, b) => b.name.localeCompare(a.name))
  else if (sortBy.value === 'type') result.sort((a, b) => a.type.localeCompare(b.type))
  return result
})

// ─── Summary stats (from analytics overview) ──────────────────────────────────

const stats = computed(() => ({
  total: analytics.overview?.total_achievements ?? 0,
  completed: analytics.overview?.completed_achievements ?? 0,
  in_progress: analytics.overview?.in_progress_achievements ?? 0,
  draft: analytics.overview?.draft_achievements ?? 0,
}))

// ─── Drag-and-drop ────────────────────────────────────────────────────────────

const collapsedSections = reactive(new Set())

function toggleCollapse(key) {
  if (collapsedSections.has(key)) collapsedSections.delete(key)
  else collapsedSections.add(key)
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

onUnmounted(() => sentinelObservers.forEach((obs) => obs.disconnect()))

// Re-fetch all sections when filters change
watch([search, typeFilter, statusFilter], () => {
  sectionsReady.value = false
  loadSections(currentFilters())
})

const hasActiveFilters = computed(
  () => search.value.trim() !== '' || typeFilter.value !== 'All' || statusFilter.value !== 'All',
)
const visibleEvents = computed(() =>
  hasActiveFilters.value ? timeline.events.filter((e) => sectionList(e.id).length > 0) : timeline.events,
)
const showUnassigned = computed(() => !hasActiveFilters.value || sectionList(null).length > 0)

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
    await loadSections(currentFilters())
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

// ─── Horizontal carousel ──────────────────────────────────────────────────────

const currentIndex = ref(0)
const horizontalItems = computed(() => [...filteredAchievements.value].sort((a, b) => a.id - b.id))
const currentCard = computed(() => horizontalItems.value[currentIndex.value] || null)
const canGoPast = computed(() => currentIndex.value > 0)
const canGoFuture = computed(() => currentIndex.value < horizontalItems.value.length - 1)
function goPast() {
  if (canGoPast.value) currentIndex.value--
}
function goFuture() {
  if (canGoFuture.value) currentIndex.value++
}
watch(filteredAchievements, () => {
  currentIndex.value = 0
})

// ─── Achievement form ─────────────────────────────────────────────────────────

const sheetOpen = ref(false)
const editingAchievement = ref(null)
const defaultCareerEventId = ref(null)

function openNew(careerEventId = null) {
  editingAchievement.value = null
  defaultCareerEventId.value = careerEventId
  sheetOpen.value = true
}

function openNewFromMobile() {
  openNew()
  mobileFiltersOpen.value = false
}

function openEdit(achievement) {
  editingAchievement.value = achievement
  defaultCareerEventId.value = null
  sheetOpen.value = true
}

async function handleSave(data) {
  if (data.id) {
    await store.update(data.id, data)
  } else {
    await store.create(data)
  }
}

async function handleDuplicate(achievement) {
  const { id: _id, created_at: _ca, updated_at: _ua, career_event_detail, ...rest } = achievement
  await store.create({
    ...rest,
    name: rest.name + ' (copy)',
    completion_date: rest.status === 'completed' ? rest.completion_date : null,
    career_event: career_event_detail?.id ?? null,
  })
}

async function handleDelete(id) {
  await store.remove(id)
}
</script>

<template>
  <SidebarProvider>
    <AppSidebar />
    <SidebarInset>
      <SiteHeader title="Achievements" />

      <div class="flex h-[calc(100svh-var(--header-height))] overflow-hidden">
        <!-- ── Main column ─────────────────────────────────────────── -->
        <div class="flex-1 flex flex-col overflow-hidden">
          <!-- Summary / view toggle bar -->
          <div
            class="flex items-center gap-4 px-5 py-2.5 border-b border-white/[0.06] shrink-0 text-xs text-muted-foreground"
          >
            <span class="font-medium text-foreground">{{ stats.total }} achievements</span>
            <template v-if="analytics.forbidden.overview">
              <span class="text-white/20">·</span>
              <RouterLink
                to="/billing"
                class="inline-flex items-center gap-1 text-yellow-400 hover:text-yellow-300 transition-colors"
              >
                <IconLock class="size-3" />Upgrade for insights
              </RouterLink>
            </template>
            <template v-else-if="!analytics.forbidden.overview">
              <span class="text-white/20">·</span>
              <span class="inline-flex items-center gap-1 text-emerald-400">
                <IconCheck class="size-3" />{{ stats.completed }} done
              </span>
              <span v-if="stats.in_progress" class="text-white/20">·</span>
              <span v-if="stats.in_progress" class="inline-flex items-center gap-1 text-blue-400">
                {{ stats.in_progress }} in progress
              </span>
              <span class="text-white/20">·</span>
              <span class="inline-flex items-center gap-1"> <IconClock class="size-3" />{{ stats.draft }} draft </span>
            </template>
            <div class="ml-auto flex items-center gap-0.5">
              <button
                v-for="[mode, icon, title] in [
                  ['grouped', IconListTree, 'Grouped'],
                  ['feed', IconLayoutList, 'Feed'],
                  ['horizontal', IconArrowsHorizontal, 'Carousel'],
                  ['table', IconTable, 'Table'],
                ]"
                :key="mode"
                class="p-1.5 rounded-md transition-colors"
                :class="
                  viewMode === mode
                    ? 'bg-secondary text-foreground'
                    : 'text-muted-foreground hover:text-foreground hover:bg-secondary/50'
                "
                :title="title"
                @click="viewMode = mode"
              >
                <component :is="icon" class="size-4" />
              </button>
            </div>
          </div>

          <!-- Loading -->
          <div v-if="timeline.loading || !sectionsReady" class="flex-1 flex items-center justify-center">
            <IconLoader2 class="size-6 animate-spin text-muted-foreground" />
          </div>

          <template v-else>
            <!-- ── Grouped (default) ──────────────────────────────── -->
            <ScrollArea v-if="viewMode === 'grouped'" class="flex-1 min-h-0">
              <div class="max-w-2xl mx-auto px-4 pb-8 pt-5 flex flex-col gap-8">
                <!-- Add position CTA / inline draft form -->
                <button
                  v-if="!newEventDraft && !hasActiveFilters"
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
                  <div class="flex items-start gap-3 group/row px-4 pt-4 pb-3">
                    <!-- Type icon - click to change -->
                    <DropdownMenu>
                      <DropdownMenuTrigger as-child>
                        <button
                          class="mt-0.5 size-8 rounded-lg border border-border flex items-center justify-center shrink-0 hover:border-muted-foreground/40 transition-colors"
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
                          class="font-semibold text-sm cursor-text rounded px-1 -mx-1 hover:bg-white/[0.06] transition-colors"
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
                          class="text-sm cursor-text rounded px-1 -mx-1 hover:bg-white/[0.06] transition-colors"
                          :class="event.organization ? 'text-muted-foreground' : 'text-muted-foreground/30 italic'"
                          @click="startEdit(event.id, 'organization', event.organization ?? '')"
                          >{{ event.organization || 'Add organization…' }}</span
                        >
                      </div>
                      <!-- Dates -->
                      <div class="flex items-center gap-1.5 mt-1.5 text-xs text-muted-foreground flex-wrap">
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
                          class="cursor-pointer hover:text-foreground transition-colors"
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
                          class="cursor-pointer hover:text-foreground transition-colors"
                          :class="event.is_current ? 'text-emerald-400/80' : ''"
                          @click="startEdit(event.id, 'end_date', event.end_date ?? '')"
                          >{{ fmtDate(event.end_date) }}</span
                        >
                        <span class="text-muted-foreground/30">·</span>
                        <span class="text-muted-foreground/50">{{
                          fmtDuration(event.start_date, event.end_date)
                        }}</span>
                      </div>
                    </div>

                    <!-- Actions -->
                    <div class="flex items-center gap-1 shrink-0">
                      <Button size="sm" variant="ghost" class="h-7 px-2 text-xs gap-1" @click="openNew(event.id)">
                        <IconPlus class="size-3.5" /> Log win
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
                            @click="timeline.remove(event.id).then(() => store.fetchAll())"
                          >
                            <IconTrash class="size-4 mr-2" /> Delete position
                          </DropdownMenuItem>
                        </DropdownMenuContent>
                      </DropdownMenu>
                      <button
                        class="h-7 px-2 rounded-md flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground hover:bg-secondary transition-colors"
                        @click="toggleCollapse(sectionKey(event.id))"
                      >
                        <IconChevronLeft
                          class="size-3.5 transition-transform duration-200"
                          :class="collapsedSections.has(sectionKey(event.id)) ? '-rotate-90' : 'rotate-90'"
                        />
                        {{ collapsedSections.has(sectionKey(event.id)) ? 'Show' : 'Hide' }}
                      </button>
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

                        <!-- Empty section placeholder -->
                        <div
                          v-if="!sectionList(event.id).length && !hasActiveFilters && !isDragging"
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

            <!-- ── Flat feed ───────────────────────────────────────── -->
            <ScrollArea v-else-if="viewMode === 'feed'" class="flex-1 min-h-0">
              <div class="max-w-2xl mx-auto px-4 pb-6 pt-4 flex flex-col gap-6">
                <AchievementCard
                  v-for="item in filteredAchievements"
                  :key="item.id"
                  :achievement="item"
                  @edit="openEdit"
                  @duplicate="handleDuplicate"
                  @delete="handleDelete"
                />
                <div
                  v-if="filteredAchievements.length === 0"
                  class="flex flex-col items-center justify-center gap-4 py-24 text-muted-foreground"
                >
                  <IconTrophy class="size-12 opacity-30" />
                  <p class="text-sm">No achievements match your filters</p>
                  <Button variant="outline" size="sm" @click="openNew()">
                    <IconPlus class="size-4" /> Log your first win
                  </Button>
                </div>
              </div>
            </ScrollArea>

            <!-- ── Carousel ────────────────────────────────────────── -->
            <div v-else-if="viewMode === 'horizontal'" class="flex-1 flex flex-col overflow-hidden">
              <div
                class="flex justify-between px-8 pb-1 pt-3 text-[11px] text-muted-foreground/50 uppercase tracking-widest shrink-0"
              >
                <span>← Past</span>
                <span>{{ currentIndex + 1 }} / {{ horizontalItems.length }}</span>
                <span>Future →</span>
              </div>
              <div class="flex-1 flex items-center gap-3 px-4 min-h-0">
                <button
                  class="shrink-0 size-9 flex items-center justify-center rounded-full border border-border transition-colors hover:bg-secondary disabled:opacity-25 disabled:cursor-not-allowed"
                  :disabled="!canGoPast"
                  @click="goPast"
                >
                  <IconChevronLeft class="size-5" />
                </button>
                <ScrollArea class="flex-1 min-w-0 max-h-full py-2">
                  <AchievementCard
                    v-if="currentCard"
                    :achievement="currentCard"
                    @edit="openEdit"
                    @duplicate="handleDuplicate"
                    @delete="handleDelete"
                  />
                  <div v-else class="flex flex-col items-center justify-center gap-4 py-24 text-muted-foreground">
                    <IconTrophy class="size-12 opacity-30" />
                    <p class="text-sm">No achievements match your filters</p>
                  </div>
                </ScrollArea>
                <button
                  class="shrink-0 size-9 flex items-center justify-center rounded-full border border-border transition-colors hover:bg-secondary disabled:opacity-25 disabled:cursor-not-allowed"
                  :disabled="!canGoFuture"
                  @click="goFuture"
                >
                  <IconChevronRight class="size-5" />
                </button>
              </div>
              <div class="flex items-center justify-center gap-1.5 py-3 shrink-0">
                <button
                  v-for="(_, i) in horizontalItems"
                  :key="i"
                  class="rounded-full transition-all"
                  :class="
                    i === currentIndex
                      ? 'w-4 h-1.5 bg-primary'
                      : 'w-1.5 h-1.5 bg-muted-foreground/30 hover:bg-muted-foreground/50'
                  "
                  @click="currentIndex = i"
                />
              </div>
            </div>

            <!-- ── Table ──────────────────────────────────────────── -->
            <ScrollArea v-else class="flex-1 min-h-0 py-4">
              <DataTable />
            </ScrollArea>
          </template>
        </div>

        <!-- ── Filter panel ────────────────────────────────────────── -->
        <div
          class="w-72 shrink-0 border-l border-border bg-card/30 flex-col hidden lg:flex"
          :class="{ '!flex': mobileFiltersOpen }"
        >
          <div class="p-4 border-b border-border flex flex-col gap-3">
            <div class="flex items-center justify-between">
              <span class="text-sm font-medium">Achievements</span>
              <span class="text-xs text-muted-foreground bg-secondary rounded-full px-2 py-0.5 font-mono">
                {{ filteredAchievements.length }}/{{ store.items.length }}
              </span>
            </div>
            <Button size="sm" class="w-full gap-1.5" @click="openNew()"> <IconPlus class="size-4" /> Log win </Button>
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
                <span class="text-xs font-medium text-muted-foreground uppercase tracking-widest">Type</span>
                <div class="flex flex-wrap gap-1.5">
                  <button
                    v-for="opt in typeOptions"
                    :key="opt.value"
                    class="px-2.5 py-1 rounded-full text-xs font-medium border transition-colors cursor-pointer"
                    :class="
                      typeFilter === opt.value
                        ? 'bg-primary text-primary-foreground border-primary'
                        : 'bg-secondary text-secondary-foreground border-transparent hover:bg-secondary/80'
                    "
                    @click="typeFilter = opt.value"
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
                    class="px-2.5 py-1 rounded-full text-xs font-medium border transition-colors cursor-pointer"
                    :class="
                      statusFilter === s.value
                        ? 'bg-primary text-primary-foreground border-primary'
                        : 'bg-secondary text-secondary-foreground border-transparent hover:bg-secondary/80'
                    "
                    @click="statusFilter = s.value"
                  >
                    {{ s.label }}
                  </button>
                </div>
              </div>
              <div class="flex flex-col gap-2">
                <span class="text-xs font-medium text-muted-foreground uppercase tracking-widest">Sort</span>
                <Select v-model="sortBy">
                  <SelectTrigger class="w-full"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem v-for="opt in SORT_OPTIONS" :key="opt.value" :value="opt.value">{{
                      opt.label
                    }}</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
          </ScrollArea>
          <div class="p-4 border-t border-border mt-auto">
            <Button variant="outline" size="sm" class="w-full gap-2">
              <IconDownload class="size-4" /> Export PDF
            </Button>
          </div>
        </div>
      </div>

      <!-- Mobile filter button -->
      <button
        class="fixed bottom-6 right-6 z-50 lg:hidden size-12 rounded-full bg-primary text-primary-foreground shadow-lg flex items-center justify-center"
        @click="mobileFiltersOpen = !mobileFiltersOpen"
      >
        <IconX v-if="mobileFiltersOpen" class="size-5" />
        <IconAdjustments v-else class="size-5" />
      </button>
      <div
        v-if="mobileFiltersOpen"
        class="fixed inset-0 z-40 bg-black/50 lg:hidden"
        @click="mobileFiltersOpen = false"
      />
      <div
        v-show="mobileFiltersOpen"
        class="fixed inset-y-0 right-0 z-50 w-80 bg-card border-l border-border flex flex-col lg:hidden"
      >
        <div class="p-4 border-b border-border flex flex-col gap-3">
          <div class="flex items-center justify-between">
            <span class="text-sm font-medium">Achievements</span>
            <span class="text-xs text-muted-foreground bg-secondary rounded-full px-2 py-0.5 font-mono"
              >{{ filteredAchievements.length }}/{{ store.items.length }}</span
            >
          </div>
          <Button size="sm" class="w-full gap-1.5" @click="openNewFromMobile">
            <IconPlus class="size-4" /> Log win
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
              <span class="text-xs font-medium text-muted-foreground uppercase tracking-widest">Type</span>
              <div class="flex flex-wrap gap-1.5">
                <button
                  v-for="opt in typeOptions"
                  :key="opt.value"
                  class="px-2.5 py-1 rounded-full text-xs font-medium border transition-colors cursor-pointer"
                  :class="
                    typeFilter === opt.value
                      ? 'bg-primary text-primary-foreground border-primary'
                      : 'bg-secondary text-secondary-foreground border-transparent hover:bg-secondary/80'
                  "
                  @click="typeFilter = opt.value"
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
                  class="px-2.5 py-1 rounded-full text-xs font-medium border transition-colors cursor-pointer"
                  :class="
                    statusFilter === s.value
                      ? 'bg-primary text-primary-foreground border-primary'
                      : 'bg-secondary text-secondary-foreground border-transparent hover:bg-secondary/80'
                  "
                  @click="statusFilter = s.value"
                >
                  {{ s.label }}
                </button>
              </div>
            </div>
            <div class="flex flex-col gap-2">
              <span class="text-xs font-medium text-muted-foreground uppercase tracking-widest">Sort</span>
              <Select v-model="sortBy"
                ><SelectTrigger class="w-full"><SelectValue /></SelectTrigger
                ><SelectContent
                  ><SelectItem v-for="opt in SORT_OPTIONS" :key="opt.value" :value="opt.value">{{
                    opt.label
                  }}</SelectItem></SelectContent
                ></Select
              >
            </div>
          </div>
        </ScrollArea>
        <div class="p-4 border-t border-border mt-auto">
          <Button variant="outline" size="sm" class="w-full gap-2"><IconDownload class="size-4" /> Export PDF</Button>
        </div>
      </div>

      <!-- Achievement form sheet -->
      <AchievementFormSheet
        v-model:open="sheetOpen"
        :achievement="editingAchievement"
        :default-career-event-id="defaultCareerEventId"
        @save="handleSave"
      />
    </SidebarInset>
  </SidebarProvider>
</template>
