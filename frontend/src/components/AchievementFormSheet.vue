<script setup>
import { ref, computed, watch } from 'vue'
import { DateFormatter, getLocalTimeZone, parseDate } from '@internationalized/date'
import { CalendarIcon } from 'lucide-vue-next'
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription } from '@/components/ui/sheet'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Calendar } from '@/components/ui/calendar'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { cn } from '@/lib/utils'
import { useTimelineStore } from '@/app/stores/timeline'
import { useAchievementsStore } from '@/app/stores/achievements'

const df = new DateFormatter('en-US', { dateStyle: 'long' })

// Sentinel: career_event value meaning "don't touch this field" in bulk mode.
// Needed because null already means "unassign" — an explicit user choice.
const BULK_NO_CHANGE = '__nochange__'

const props = defineProps({
  open: { type: Boolean, required: true },
  achievement: { type: Object, default: null },
  defaultCareerEventId: { type: Number, default: null },
  bulkMode: { type: Boolean, default: false },
  bulkCount: { type: Number, default: 0 },
})

const emit = defineEmits(['update:open', 'save'])

const timeline = useTimelineStore()
const achievements = useAchievementsStore()
const formDisabled = computed(() => isNew.value && achievements.isLimitReached)

// Writable computed so reka-ui's DialogRoot can close directly via v-model
const localOpen = computed({
  get: () => props.open,
  set: (val) => emit('update:open', val),
})

const isNew = computed(() => !props.bulkMode && !props.achievement)

const defaultForm = () => ({
  name: '',
  type: 'skill',
  other_type_name: '',
  description: '',
  status: 'draft',
  completion_date: '',
  tags: '',
  career_event: null,
})

// Bulk form: BULK_NO_CHANGE sentinel = "don't touch this field"
const defaultBulkForm = () => ({
  name: '',
  type: BULK_NO_CHANGE,
  other_type_name: '',
  description: '',
  status: BULK_NO_CHANGE,
  completion_date: '',
  tags: '',
  career_event: BULK_NO_CHANGE,
})

const form = ref(defaultForm())

watch(
  () => props.open,
  (val) => {
    if (!val) return
    if (props.bulkMode) {
      form.value = defaultBulkForm()
    } else if (props.achievement) {
      form.value = {
        ...props.achievement,
        other_type_name: props.achievement.other_type_name ?? '',
        tags: Array.isArray(props.achievement.tags)
          ? props.achievement.tags.join(', ')
          : (props.achievement.tags ?? ''),
        completion_date: props.achievement.completion_date ?? '',
        career_event: props.achievement.career_event ?? null,
      }
    } else {
      form.value = {
        ...defaultForm(),
        career_event: props.defaultCareerEventId,
      }
    }
  },
)

// Unified model value for the career_event select
const careerEventValue = computed(() => {
  if (props.bulkMode) {
    if (form.value.career_event === BULK_NO_CHANGE) return BULK_NO_CHANGE
    if (form.value.career_event == null) return 'none'
    return String(form.value.career_event)
  }
  return form.value.career_event != null ? String(form.value.career_event) : 'none'
})

function handleCareerEventUpdate(val) {
  if (props.bulkMode) {
    if (val === BULK_NO_CHANGE) form.value.career_event = BULK_NO_CHANGE
    else if (val === 'none') form.value.career_event = null
    else form.value.career_event = Number(val)
  } else {
    form.value.career_event = val === 'none' ? null : Number(val)
  }
}

const calendarDate = computed({
  get: () => {
    if (!form.value.completion_date) return undefined
    try {
      return parseDate(form.value.completion_date)
    } catch {
      return undefined
    }
  },
  set: (val) => {
    form.value.completion_date = val ? val.toString() : ''
    dateError.value = false
  },
})

const nameError = ref(false)
const dateError = ref(false)

const needsDate = computed(() => form.value.status === 'completed')

function save() {
  if (props.bulkMode) {
    saveBulk()
    return
  }

  nameError.value = false
  dateError.value = false

  if (!form.value.name.trim()) {
    nameError.value = true
    return
  }
  if (needsDate.value && !form.value.completion_date) {
    dateError.value = true
    return
  }

  const tags = form.value.tags
    .split(',')
    .map((t) => t.trim())
    .filter(Boolean)

  const payload = {
    name: form.value.name.trim(),
    type: form.value.type,
    other_type_name: form.value.type === 'other' ? (form.value.other_type_name?.trim() ?? '') : '',
    description: form.value.description,
    status: form.value.status,
    completion_date: needsDate.value ? form.value.completion_date : null,
    tags,
    career_event: form.value.career_event ?? null,
  }

  if (props.achievement?.id) {
    payload.id = props.achievement.id
  }

  emit('save', payload)
  localOpen.value = false
}

function saveBulk() {
  dateError.value = false

  if (needsDate.value && !form.value.completion_date) {
    dateError.value = true
    return
  }

  const payload = {}

  if (form.value.type !== BULK_NO_CHANGE) {
    payload.type = form.value.type
    payload.other_type_name = form.value.type === 'other' ? (form.value.other_type_name?.trim() ?? '') : ''
  }

  if (form.value.status !== BULK_NO_CHANGE) {
    payload.status = form.value.status
    payload.completion_date = form.value.status === 'completed' ? form.value.completion_date : null
  }

  if (form.value.career_event !== BULK_NO_CHANGE) {
    payload.career_event = form.value.career_event
  }

  if (form.value.tags.trim()) {
    payload.tags = form.value.tags
      .split(',')
      .map((t) => t.trim())
      .filter(Boolean)
  }

  emit('save', payload)
  localOpen.value = false
}
</script>

<template>
  <Sheet v-model:open="localOpen">
    <SheetContent class="w-full sm:max-w-lg flex flex-col gap-0 p-0">
      <SheetHeader class="px-6 pt-6 pb-4 border-b border-border">
        <SheetTitle>{{
          bulkMode
            ? `Edit ${bulkCount} achievement${bulkCount !== 1 ? 's' : ''}`
            : isNew
              ? 'Log a win'
              : 'Edit achievement'
        }}</SheetTitle>
        <SheetDescription>
          {{
            bulkMode
              ? 'Only fields you set will be applied to all selected achievements.'
              : isNew
                ? 'Capture what you shipped, fixed, or led.'
                : 'Update the details of this achievement.'
          }}
        </SheetDescription>
      </SheetHeader>

      <div class="flex-1 overflow-y-auto px-6 py-5 flex flex-col gap-5">
        <!-- Name (hidden in bulk mode — each achievement keeps its own name) -->
        <div v-if="!bulkMode" class="flex flex-col gap-1.5">
          <Label for="name">What did you do? <span class="text-destructive">*</span></Label>
          <Input
            id="name"
            v-model="form.name"
            placeholder="e.g. Reduced API latency by 40%"
            :disabled="formDisabled"
            :class="nameError ? 'border-destructive focus-visible:ring-destructive' : ''"
            @input="nameError = false"
          />
          <p v-if="nameError" class="text-xs text-destructive">Title is required.</p>
        </div>

        <!-- Description (hidden in bulk mode) -->
        <div v-if="!bulkMode" class="flex flex-col gap-1.5">
          <Label for="description">What was the impact?</Label>
          <Textarea
            id="description"
            v-model="form.description"
            placeholder="e.g. P95 latency dropped from 800ms to 480ms, improving checkout conversion"
            class="resize-none"
            rows="3"
            :disabled="formDisabled"
          />
          <p class="text-xs text-muted-foreground">Be specific - numbers make stronger promo cases.</p>
        </div>

        <!-- Type + Status row -->
        <div class="grid grid-cols-2 gap-4">
          <div class="flex flex-col gap-1.5">
            <Label>Type</Label>
            <Select v-model="form.type" :disabled="formDisabled">
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem v-if="bulkMode" :value="BULK_NO_CHANGE">No change</SelectItem>
                <SelectItem value="skill">Skill</SelectItem>
                <SelectItem value="project">Project</SelectItem>
                <SelectItem value="cert">Certification</SelectItem>
                <SelectItem value="event">Community & Events</SelectItem>
                <SelectItem value="milestone">Milestone</SelectItem>
                <SelectItem value="other">Other</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div class="flex flex-col gap-1.5">
            <Label>Status</Label>
            <Select v-model="form.status" :disabled="formDisabled">
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem v-if="bulkMode" :value="BULK_NO_CHANGE">No change</SelectItem>
                <SelectItem value="draft">Draft</SelectItem>
                <SelectItem value="in_progress">In Progress</SelectItem>
                <SelectItem value="completed">Completed</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>

        <!-- Custom type name (only when type = other) -->
        <div v-if="form.type === 'other'" class="flex flex-col gap-1.5">
          <Label for="other_type_name">Custom type name</Label>
          <Input
            id="other_type_name"
            v-model="form.other_type_name"
            placeholder="e.g. Open Source, Speaking, Writing…"
            :disabled="formDisabled"
          />
        </div>

        <!-- Completion date -->
        <div v-if="needsDate" class="flex flex-col gap-1.5">
          <Label>Completion date <span class="text-destructive">*</span></Label>
          <Popover>
            <PopoverTrigger as-child>
              <Button
                variant="outline"
                :disabled="formDisabled"
                :class="cn('w-full justify-start text-left font-normal', !calendarDate && 'text-muted-foreground', dateError && 'border-destructive')"
              >
                <CalendarIcon class="mr-2 h-4 w-4" />
                {{ calendarDate ? df.format(calendarDate.toDate(getLocalTimeZone())) : 'Pick a date' }}
              </Button>
            </PopoverTrigger>
            <PopoverContent class="w-auto p-0">
              <Calendar v-model="calendarDate" layout="month-and-year" />
            </PopoverContent>
          </Popover>
          <p v-if="dateError" class="text-xs text-destructive">Completion date is required when status is completed.</p>
        </div>

        <!-- Career position -->
        <div class="flex flex-col gap-1.5">
          <Label>Career position</Label>
          <Select :model-value="careerEventValue" :disabled="formDisabled" @update:model-value="handleCareerEventUpdate">
            <SelectTrigger class="w-full"><SelectValue :placeholder="bulkMode ? 'No change' : 'Unassigned'" /></SelectTrigger>
            <SelectContent>
              <SelectItem v-if="bulkMode" :value="BULK_NO_CHANGE">No change</SelectItem>
              <SelectItem value="none">None (unassigned)</SelectItem>
              <SelectItem v-for="ev in timeline.events" :key="ev.id" :value="String(ev.id)">
                {{ ev.organization ? `${ev.title} @ ${ev.organization}` : ev.title }}
              </SelectItem>
            </SelectContent>
          </Select>
          <p class="text-xs text-muted-foreground">Link to a role for career narrative context.</p>
        </div>

        <!-- Tags -->
        <div class="flex flex-col gap-1.5">
          <Label for="tags">Tags</Label>
          <Input id="tags" v-model="form.tags" placeholder="e.g. python, api, performance" :disabled="formDisabled" />
          <p class="text-xs text-muted-foreground">
            {{ bulkMode ? 'Comma-separated. Leave blank to keep existing tags.' : 'Comma-separated tags for filtering and search.' }}
          </p>
        </div>
      </div>

      <div v-if="isNew && achievements.isLimitReached" class="px-6 pt-3 pb-3 shrink-0">
        <div class="flex items-center justify-between rounded-md border border-amber-500/30 bg-amber-500/5 px-3 py-2 text-xs text-amber-400">
          <span>Free plan limit reached ({{ achievements.FREE_LIMIT }} achievements)</span>
          <RouterLink to="/billing" class="font-medium underline underline-offset-2 hover:text-amber-300 transition-colors">
            Upgrade
          </RouterLink>
        </div>
      </div>
      <div class="px-6 py-4 border-t border-border flex items-center gap-2 shrink-0">
        <Button class="flex-1" :disabled="isNew && achievements.isLimitReached" @click="save">
          {{ bulkMode ? 'Apply to all' : isNew ? 'Log win' : 'Save changes' }}
        </Button>
        <Button variant="outline" @click="localOpen = false">Cancel</Button>
      </div>
    </SheetContent>
  </Sheet>
</template>
