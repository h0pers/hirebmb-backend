<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import {
  IconPlus,
  IconPencil,
  IconTrash,
  IconLoader2,
  IconTimeline,
  IconTrophy,
  IconCalendar,
  IconDots,
} from '@tabler/icons-vue'

import AppSidebar from '@/components/AppSidebar.vue'
import SiteHeader from '@/components/SiteHeader.vue'
import { SidebarInset, SidebarProvider } from '@/components/ui/sidebar'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription } from '@/components/ui/sheet'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'

import { useTimelineStore } from '@/app/stores/timeline'
import { useAchievementsStore } from '@/app/stores/achievements'
import { fmtDate, fmtDuration } from '@/app/lib/date.js'
import { EVENT_TYPES, EVENT_TYPE_ENTRIES } from '@/app/lib/eventTypes.js'

const timeline = useTimelineStore()
const achievements = useAchievementsStore()

onMounted(async () => {
  await Promise.all([timeline.fetchAll(), achievements.fetchAll()])
})

function eventYear(event) {
  return event.start_date?.split('-')[0]
}

// ─── Grouped data ─────────────────────────────────────────────────────────────

const achievementsByEvent = computed(() => {
  const map = {}
  for (const a of achievements.items) {
    const evId = a.career_event_detail?.id ?? null
    if (!map[evId]) map[evId] = []
    map[evId].push(a)
  }
  return map
})

const unassigned = computed(() => achievementsByEvent.value[null] ?? [])

// Group events by year for year markers
const eventsByYear = computed(() => {
  const years = []
  let lastYear = null
  for (const ev of timeline.events) {
    const yr = eventYear(ev)
    if (yr !== lastYear) {
      years.push({ year: yr, first: true })
      lastYear = yr
    } else {
      years.push({ year: yr, first: false })
    }
  }
  return years
})

// ─── Form sheet ───────────────────────────────────────────────────────────────

const sheetOpen = ref(false)
const editingEvent = ref(null)
const saveError = ref('')
const saving = ref(false)

const defaultForm = () => ({
  title: '',
  organization: '',
  type: 'job',
  start_date: '',
  end_date: '',
})

const form = ref(defaultForm())

watch(sheetOpen, (val) => {
  if (!val) return
  if (editingEvent.value) {
    form.value = {
      title: editingEvent.value.title,
      organization: editingEvent.value.organization ?? '',
      type: editingEvent.value.type,
      start_date: editingEvent.value.start_date ?? '',
      end_date: editingEvent.value.end_date ?? '',
    }
  } else {
    form.value = defaultForm()
  }
  saveError.value = ''
})

function openNew() {
  editingEvent.value = null
  sheetOpen.value = true
}

function openEdit(event) {
  editingEvent.value = event
  sheetOpen.value = true
}

async function saveEvent() {
  saveError.value = ''
  if (!form.value.title.trim()) {
    saveError.value = 'Title is required.'
    return
  }
  if (!form.value.start_date) {
    saveError.value = 'Start date is required.'
    return
  }
  saving.value = true
  try {
    const payload = {
      title: form.value.title.trim(),
      organization: form.value.organization.trim(),
      type: form.value.type,
      start_date: form.value.start_date,
      end_date: form.value.end_date || null,
    }
    if (editingEvent.value) {
      await timeline.update(editingEvent.value.id, payload)
    } else {
      await timeline.create(payload)
    }
    sheetOpen.value = false
  } catch (e) {
    saveError.value = e.data?.detail ?? e.data?.non_field_errors?.[0] ?? 'Failed to save.'
  } finally {
    saving.value = false
  }
}

// ─── Delete ───────────────────────────────────────────────────────────────────

async function deleteEvent(id) {
  await timeline.remove(id)
}

const isNew = computed(() => !editingEvent.value)
</script>

<template>
  <SidebarProvider>
    <AppSidebar />
    <SidebarInset>
      <SiteHeader title="Career Timeline" />

      <div class="flex-1 overflow-y-auto">
        <div class="max-w-3xl mx-auto px-4 py-8">
          <!-- Loading -->
          <div v-if="timeline.loading" class="flex items-center justify-center py-32">
            <IconLoader2 class="size-6 animate-spin text-muted-foreground" />
          </div>

          <!-- Error -->
          <div v-else-if="timeline.error" class="flex items-center justify-center py-32">
            <p class="text-sm text-destructive">Failed to load timeline. Please refresh.</p>
          </div>

          <template v-else>
            <!-- Header row -->
            <div class="flex items-center justify-between mb-8">
              <div>
                <h2 class="text-lg font-semibold">Career history</h2>
                <p class="text-sm text-muted-foreground mt-0.5">
                  {{ timeline.events.length }} position{{ timeline.events.length !== 1 ? 's' : '' }} &middot;
                  {{ achievements.items.length }} achievement{{ achievements.items.length !== 1 ? 's' : '' }}
                </p>
              </div>
              <Button size="sm" @click="openNew">
                <IconPlus class="size-4" />
                Add position
              </Button>
            </div>

            <!-- Empty state -->
            <div
              v-if="timeline.events.length === 0"
              class="flex flex-col items-center justify-center gap-4 py-32 text-muted-foreground"
            >
              <IconTimeline class="size-12 opacity-30" />
              <div class="text-center">
                <p class="text-sm font-medium">No career history yet</p>
                <p class="text-xs mt-1 opacity-70">
                  Add your jobs, education, and freelance work to build your timeline.
                </p>
              </div>
              <Button size="sm" @click="openNew">
                <IconPlus class="size-4" />
                Add first position
              </Button>
            </div>

            <!-- Timeline -->
            <div v-else class="relative">
              <!-- Vertical spine -->
              <div class="absolute left-[19px] top-2 bottom-0 w-px bg-border" />

              <div class="flex flex-col gap-0">
                <div v-for="(event, idx) in timeline.events" :key="event.id" class="relative flex gap-6 pb-8">
                  <!-- Year label -->
                  <div
                    v-if="eventsByYear[idx]?.first"
                    class="absolute -top-5 left-0 text-[11px] font-mono text-muted-foreground/50 uppercase tracking-widest pl-10"
                  >
                    {{ eventsByYear[idx].year }}
                  </div>

                  <!-- Dot -->
                  <div class="shrink-0 mt-1 relative z-10">
                    <div class="size-10 rounded-full border-2 border-border bg-card flex items-center justify-center">
                      <component
                        :is="EVENT_TYPES[event.type]?.icon ?? IconDots"
                        class="size-4"
                        :class="EVENT_TYPES[event.type]?.color ?? 'text-muted-foreground'"
                      />
                    </div>
                  </div>

                  <!-- Card -->
                  <div class="flex-1 min-w-0">
                    <div class="rounded-xl border border-border bg-card/50 p-4 group">
                      <!-- Card header -->
                      <div class="flex items-start justify-between gap-3">
                        <div class="min-w-0 flex-1">
                          <div class="flex flex-wrap items-center gap-2 mb-1">
                            <!-- Type badge -->
                            <span
                              class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium border"
                              :class="EVENT_TYPES[event.type]?.badge"
                            >
                              {{ EVENT_TYPES[event.type]?.label ?? event.type_label }}
                            </span>
                            <!-- Current badge -->
                            <span
                              v-if="event.is_current"
                              class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium bg-emerald-400/10 text-emerald-400 border border-emerald-400/20"
                            >
                              Current
                            </span>
                          </div>
                          <h3 class="font-semibold text-sm leading-tight truncate">
                            {{ event.title }}
                          </h3>
                          <p v-if="event.organization" class="text-sm text-muted-foreground mt-0.5 truncate">
                            {{ event.organization }}
                          </p>
                        </div>

                        <!-- Actions -->
                        <DropdownMenu>
                          <DropdownMenuTrigger as-child>
                            <button
                              class="size-7 rounded-md flex items-center justify-center text-muted-foreground hover:text-foreground hover:bg-secondary transition-colors opacity-0 group-hover:opacity-100"
                            >
                              <IconDots class="size-4" />
                            </button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end" class="w-36">
                            <DropdownMenuItem @click="openEdit(event)">
                              <IconPencil class="size-4 mr-2" />
                              Edit
                            </DropdownMenuItem>
                            <DropdownMenuItem
                              class="text-destructive focus:text-destructive"
                              @click="deleteEvent(event.id)"
                            >
                              <IconTrash class="size-4 mr-2" />
                              Delete
                            </DropdownMenuItem>
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </div>

                      <!-- Duration -->
                      <div class="flex items-center gap-1.5 mt-2 text-xs text-muted-foreground">
                        <IconCalendar class="size-3.5 shrink-0" />
                        <span>
                          {{ fmtDate(event.start_date) }} - {{ fmtDate(event.end_date) }}
                          <span class="text-muted-foreground/50">
                            &middot; {{ fmtDuration(event.start_date, event.end_date) }}</span
                          >
                        </span>
                      </div>

                      <!-- Achievements -->
                      <div v-if="achievementsByEvent[event.id]?.length" class="mt-3 pt-3 border-t border-border/50">
                        <p class="text-[11px] font-medium text-muted-foreground uppercase tracking-widest mb-2">
                          Achievements
                        </p>
                        <div class="flex flex-col gap-1.5">
                          <div
                            v-for="achievement in achievementsByEvent[event.id]"
                            :key="achievement.id"
                            class="flex items-start gap-2 text-sm"
                          >
                            <IconTrophy class="size-3.5 shrink-0 mt-0.5 text-yellow-400/70" />
                            <span class="leading-tight text-foreground/80">{{ achievement.name }}</span>
                            <span
                              v-if="achievement.status === 'completed'"
                              class="ml-auto shrink-0 text-[10px] font-medium text-emerald-400/70"
                              >done</span
                            >
                            <span
                              v-else-if="achievement.status === 'in_progress'"
                              class="ml-auto shrink-0 text-[10px] font-medium text-blue-400/70"
                              >in progress</span
                            >
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <!-- Unassigned achievements -->
              <div v-if="unassigned.length" class="mt-4 relative">
                <div class="absolute left-[19px] top-0 h-4 w-px bg-border" />
                <div class="flex gap-6">
                  <div class="shrink-0 mt-1 relative z-10">
                    <div
                      class="size-10 rounded-full border-2 border-border border-dashed bg-card/30 flex items-center justify-center"
                    >
                      <IconTrophy class="size-4 text-muted-foreground/40" />
                    </div>
                  </div>
                  <div class="flex-1 min-w-0 rounded-xl border border-border border-dashed bg-card/20 p-4">
                    <p class="text-[11px] font-medium text-muted-foreground uppercase tracking-widest mb-2">
                      Unassigned achievements
                    </p>
                    <div class="flex flex-col gap-1.5">
                      <div
                        v-for="achievement in unassigned"
                        :key="achievement.id"
                        class="flex items-start gap-2 text-sm"
                      >
                        <IconTrophy class="size-3.5 shrink-0 mt-0.5 text-yellow-400/50" />
                        <span class="leading-tight text-foreground/60">{{ achievement.name }}</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </template>
        </div>
      </div>

      <!-- Form sheet -->
      <Sheet :open="sheetOpen" @update:open="sheetOpen = $event">
        <SheetContent class="w-full sm:max-w-lg flex flex-col gap-0 p-0">
          <SheetHeader class="px-6 pt-6 pb-4 border-b border-border">
            <SheetTitle>{{ isNew ? 'Add position' : 'Edit position' }}</SheetTitle>
            <SheetDescription>
              {{
                isNew
                  ? 'Add a job, education, freelance, or other career event.'
                  : 'Update the details of this position.'
              }}
            </SheetDescription>
          </SheetHeader>

          <div class="flex-1 overflow-y-auto px-6 py-5 flex flex-col gap-5">
            <!-- Title -->
            <div class="flex flex-col gap-1.5">
              <Label for="ev-title">Role / Title <span class="text-destructive">*</span></Label>
              <Input id="ev-title" v-model="form.title" placeholder="e.g. Senior Software Engineer" />
            </div>

            <!-- Organization -->
            <div class="flex flex-col gap-1.5">
              <Label for="ev-org">Organization</Label>
              <Input id="ev-org" v-model="form.organization" placeholder="e.g. Acme Corp" />
            </div>

            <!-- Type -->
            <div class="flex flex-col gap-1.5">
              <Label>Type</Label>
              <Select v-model="form.type">
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem v-for="[key, cfg] in EVENT_TYPE_ENTRIES" :key="key" :value="key">{{
                    cfg.label
                  }}</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <!-- Dates -->
            <div class="grid grid-cols-2 gap-4">
              <div class="flex flex-col gap-1.5">
                <Label for="ev-start">Start date <span class="text-destructive">*</span></Label>
                <Input id="ev-start" v-model="form.start_date" type="date" />
              </div>
              <div class="flex flex-col gap-1.5">
                <Label for="ev-end">End date</Label>
                <Input id="ev-end" v-model="form.end_date" type="date" placeholder="Leave blank if current" />
                <p class="text-xs text-muted-foreground">Leave blank if ongoing</p>
              </div>
            </div>

            <p v-if="saveError" class="text-sm text-destructive">{{ saveError }}</p>
          </div>

          <div class="px-6 py-4 border-t border-border flex items-center justify-end gap-2 shrink-0">
            <Button variant="outline" @click="sheetOpen = false">Cancel</Button>
            <Button :disabled="saving" @click="saveEvent">
              <IconLoader2 v-if="saving" class="size-4 animate-spin" />
              {{ isNew ? 'Add position' : 'Save changes' }}
            </Button>
          </div>
        </SheetContent>
      </Sheet>
    </SidebarInset>
  </SidebarProvider>
</template>
