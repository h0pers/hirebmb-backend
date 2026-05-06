<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { IconChevronDown, IconChevronRight, IconDots } from '@tabler/icons-vue'
import { Checkbox } from '@/components/ui/checkbox'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  Pagination,
  PaginationContent,
  PaginationEllipsis,
  PaginationItem,
  PaginationNext,
  PaginationPrevious,
} from '@/components/ui/pagination'
import { fmtDate } from '@/app/lib/date.js'

interface CareerEvent {
  id: number
  title: string
  organization?: string | null
  type: string
  start_date: string
  end_date?: string | null
  is_current?: boolean
}

interface Achievement {
  id: number
  name: string
  type: string
  status: string
  career_event: number | null
  completion_date: string | null
  [key: string]: unknown
}

interface EventRow {
  _type: 'event'
  _key: number
  title: string
  event: CareerEvent | null
  children: Achievement[]
}

interface AchRow {
  _type: 'achievement'
  _key: number
  achievement: Achievement
}

type DisplayRow = EventRow | AchRow

const props = defineProps<{
  items: Achievement[]
  events: CareerEvent[]
  hasFilter: boolean
  page: number
  total: number
  pageSize: number
}>()

const emit = defineEmits<{
  selectionChange: [ids: Set<number>]
  edit: [achievement: Achievement]
  'update:page': [page: number]
}>()

// ── Collapse ──────────────────────────────────────────────────────────────────

const collapsedEventIds = ref<Set<number>>(new Set())

function toggleCollapse(id: number) {
  const next = new Set(collapsedEventIds.value)
  if (next.has(id)) next.delete(id)
  else next.add(id)
  collapsedEventIds.value = next
}

// ── Children index ────────────────────────────────────────────────────────────

const childrenByEvent = computed(() => {
  const map = new Map<number | null, Achievement[]>()
  for (const a of props.items) {
    const key = a.career_event ?? null
    if (!map.has(key)) map.set(key, [])
    map.get(key)!.push(a)
  }
  return map
})

// ── Flat display rows (event headers + visible achievement children) ───────────

const displayRows = computed<DisplayRow[]>(() => {
  const rows: DisplayRow[] = []

  for (const event of props.events) {
    const children = childrenByEvent.value.get(event.id) ?? []
    if (props.hasFilter && children.length === 0) continue
    rows.push({ _type: 'event', _key: event.id, title: event.title, event, children })
    if (!collapsedEventIds.value.has(event.id)) {
      for (const a of children) {
        rows.push({ _type: 'achievement', _key: a.id, achievement: a })
      }
    }
  }

  const unassigned = childrenByEvent.value.get(null) ?? []
  if (!props.hasFilter || unassigned.length > 0) {
    rows.push({ _type: 'event', _key: -1, title: 'Unassigned', event: null, children: unassigned })
    if (!collapsedEventIds.value.has(-1)) {
      for (const a of unassigned) {
        rows.push({ _type: 'achievement', _key: a.id, achievement: a })
      }
    }
  }

  return rows
})

// ── Selection ─────────────────────────────────────────────────────────────────

const selectedIds = ref<Set<number>>(new Set())

function clearSelection() {
  selectedIds.value = new Set()
}

defineExpose({ clearSelection })

watch(selectedIds, (val) => {
  emit('selectionChange', val)
})

const headerState = computed<boolean | 'indeterminate'>(() => {
  const ids = props.items.map((a) => a.id)
  if (ids.length === 0) return false
  const n = ids.filter((id) => selectedIds.value.has(id)).length
  if (n === ids.length) return true
  if (n > 0) return 'indeterminate'
  return false
})

// Keyed by event._key (-1 for Unassigned)
const eventStates = computed<Map<number, boolean | 'indeterminate'>>(() => {
  const map = new Map<number, boolean | 'indeterminate'>()
  childrenByEvent.value.forEach((children, key) => {
    const k = key ?? -1
    if (children.length === 0) { map.set(k, false); return }
    const n = children.filter((a) => selectedIds.value.has(a.id)).length
    if (n === children.length) map.set(k, true)
    else if (n > 0) map.set(k, 'indeterminate')
    else map.set(k, false)
  })
  return map
})

function toggleAll(checked: boolean | 'indeterminate') {
  const next = new Set(selectedIds.value)
  props.items.forEach((a) => (checked ? next.add(a.id) : next.delete(a.id)))
  selectedIds.value = next
}

function toggleEvent(children: Achievement[], checked: boolean | 'indeterminate') {
  const next = new Set(selectedIds.value)
  children.forEach((a) => (checked ? next.add(a.id) : next.delete(a.id)))
  selectedIds.value = next
}

function toggleAchievement(id: number, checked: boolean | 'indeterminate') {
  const next = new Set(selectedIds.value)
  if (checked) next.add(id)
  else next.delete(id)
  selectedIds.value = next
}

// ── Labels ────────────────────────────────────────────────────────────────────

const TYPE_LABELS: Record<string, string> = {
  skill: 'Skill',
  project: 'Project',
  cert: 'Certification',
  event: 'Community & Events',
  milestone: 'Milestone',
  other: 'Other',
}

const EVENT_TYPE_LABELS: Record<string, string> = {
  job: 'Job',
  education: 'Education',
  freelance: 'Freelance',
  volunteer: 'Volunteer',
  other: 'Other',
}

const STATUS_LABELS: Record<string, string> = {
  completed: 'Completed',
  in_progress: 'In Progress',
  draft: 'Draft',
}
</script>

<template>
  <div class="flex flex-col flex-1 min-h-0 min-w-0">
  <ScrollArea orientation="both" class="flex-1 min-h-0">
    <div class="px-5">
    <Table>
      <TableHeader class="sticky top-0 z-10 bg-background">
        <TableRow>
          <TableHead class="w-10">
            <Checkbox
              :model-value="headerState"
              aria-label="Select all"
              @update:model-value="toggleAll"
              @click.stop
            />
          </TableHead>
          <TableHead>Name</TableHead>
          <TableHead>Type</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Completed</TableHead>
          <TableHead class="w-10" />
        </TableRow>
      </TableHeader>

      <TableBody>
        <template v-if="displayRows.length">
          <template v-for="row in displayRows" :key="row._type + '-' + row._key">

            <!-- Career position row -->
            <TableRow v-if="row._type === 'event'" class="bg-muted/20 hover:bg-muted/30">
              <TableCell>
                <Checkbox
                  :model-value="eventStates.get(row._key) ?? false"
                  :aria-label="`Select all under ${row.title}`"
                  @update:model-value="(v) => toggleEvent(row.children, v)"
                  @click.stop
                />
              </TableCell>
              <TableCell>
                <div class="flex items-center gap-2 py-0.5">
                  <button
                    class="size-5 flex items-center justify-center text-muted-foreground hover:text-foreground transition-colors shrink-0"
                    @click.stop="toggleCollapse(row._key)"
                  >
                    <IconChevronDown v-if="!collapsedEventIds.has(row._key)" class="size-3.5" />
                    <IconChevronRight v-else class="size-3.5" />
                  </button>
                  <div class="flex flex-col min-w-0">
                    <span class="font-semibold text-sm leading-tight">{{ row.title }}</span>
                    <span v-if="row.event" class="text-xs text-muted-foreground leading-tight mt-0.5">
                      {{
                        [
                          row.event.organization,
                          row.event.start_date
                            ? `${fmtDate(row.event.start_date)} – ${fmtDate(row.event.end_date ?? null)}`
                            : null,
                        ]
                          .filter(Boolean)
                          .join(' · ')
                      }}
                    </span>
                  </div>
                </div>
              </TableCell>
              <TableCell class="text-xs text-muted-foreground">
                {{ row.event ? (EVENT_TYPE_LABELS[row.event.type] ?? row.event.type) : '' }}
              </TableCell>
              <TableCell />
              <TableCell />
              <TableCell />
            </TableRow>

            <!-- Achievement row -->
            <TableRow
              v-else
              :data-state="selectedIds.has(row._key) ? 'selected' : undefined"
              class="cursor-pointer"
              @click="emit('edit', row.achievement)"
            >
              <TableCell @click.stop>
                <Checkbox
                  :model-value="selectedIds.has(row._key)"
                  aria-label="Select row"
                  @update:model-value="(v) => toggleAchievement(row._key, v)"
                />
              </TableCell>
              <TableCell>
                <div class="flex items-center gap-1.5 pl-7">
                  <span class="text-muted-foreground/30 text-xs select-none">└</span>
                  <span class="text-sm">{{ row.achievement.name }}</span>
                </div>
              </TableCell>
              <TableCell class="text-xs text-muted-foreground">
                {{ TYPE_LABELS[row.achievement.type] ?? row.achievement.type }}
              </TableCell>
              <TableCell>
                <span
                  class="text-xs"
                  :class="
                    row.achievement.status === 'completed'
                      ? 'text-emerald-400'
                      : row.achievement.status === 'in_progress'
                        ? 'text-blue-400'
                        : 'text-muted-foreground'
                  "
                >
                  {{ STATUS_LABELS[row.achievement.status] ?? row.achievement.status }}
                </span>
              </TableCell>
              <TableCell class="text-xs text-muted-foreground">
                {{ row.achievement.completion_date ? fmtDate(row.achievement.completion_date) : '—' }}
              </TableCell>
              <TableCell @click.stop>
                <button
                  class="size-7 rounded-md flex items-center justify-center text-muted-foreground hover:text-foreground hover:bg-secondary transition-colors"
                  @click="emit('edit', row.achievement)"
                >
                  <IconDots class="size-3.5" />
                </button>
              </TableCell>
            </TableRow>

          </template>
        </template>

        <TableRow v-else>
          <TableCell colspan="6" class="h-24 text-center text-muted-foreground">
            No achievements match your filters.
          </TableCell>
        </TableRow>
      </TableBody>
    </Table>
    </div>
  </ScrollArea>

  <div v-if="total > pageSize" class="py-3 border-t border-border shrink-0">
    <Pagination
      :total="total"
      :items-per-page="pageSize"
      :page="page"
      :sibling-count="1"
      show-edges
      @update:page="emit('update:page', $event)"
    >
      <PaginationContent v-slot="{ items: pages }">
        <PaginationPrevious />
        <template v-for="item in pages" :key="item.type === 'page' ? item.value : `${item.type}-${item.value}`">
          <PaginationItem
            v-if="item.type === 'page'"
            :value="item.value"
            :is-active="item.value === page"
          >
            {{ item.value }}
          </PaginationItem>
          <PaginationEllipsis v-else :index="item.value" />
        </template>
        <PaginationNext />
      </PaginationContent>
    </Pagination>
  </div>
  </div>
</template>
