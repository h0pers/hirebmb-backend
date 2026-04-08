<script setup>
import { ref, computed, watch } from 'vue'
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription } from '@/components/ui/sheet'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { useTimelineStore } from '@/app/stores/timeline'

const props = defineProps({
  open: { type: Boolean, required: true },
  achievement: { type: Object, default: null },
  defaultCareerEventId: { type: Number, default: null },
})

const emit = defineEmits(['update:open', 'save'])

const timeline = useTimelineStore()

// Writable computed so reka-ui's DialogRoot can close directly via v-model
const localOpen = computed({
  get: () => props.open,
  set: (val) => emit('update:open', val),
})

const isNew = computed(() => !props.achievement)

const defaultForm = () => ({
  name: '',
  type: 'skill',
  description: '',
  status: 'draft',
  completion_date: '',
  tags: '',
  career_event: null,
})

const form = ref(defaultForm())

watch(
  () => props.open,
  (val) => {
    if (!val) return
    if (props.achievement) {
      form.value = {
        ...props.achievement,
        tags: Array.isArray(props.achievement.tags)
          ? props.achievement.tags.join(', ')
          : (props.achievement.tags ?? ''),
        completion_date: props.achievement.completion_date ?? '',
        career_event: props.achievement.career_event_detail?.id ?? null,
      }
    } else {
      form.value = {
        ...defaultForm(),
        career_event: props.defaultCareerEventId,
      }
    }
  },
)

const nameError = ref(false)
const dateError = ref(false)

const needsDate = computed(() => form.value.status === 'completed')

function save() {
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
</script>

<template>
  <Sheet v-model:open="localOpen">
    <SheetContent class="w-full sm:max-w-lg flex flex-col gap-0 p-0">
      <SheetHeader class="px-6 pt-6 pb-4 border-b border-border">
        <SheetTitle>{{ isNew ? 'Log a win' : 'Edit achievement' }}</SheetTitle>
        <SheetDescription>
          {{ isNew ? 'Capture what you shipped, fixed, or led.' : 'Update the details of this achievement.' }}
        </SheetDescription>
      </SheetHeader>

      <div class="flex-1 overflow-y-auto px-6 py-5 flex flex-col gap-5">
        <!-- Name -->
        <div class="flex flex-col gap-1.5">
          <Label for="name">What did you do? <span class="text-destructive">*</span></Label>
          <Input
            id="name"
            v-model="form.name"
            placeholder="e.g. Reduced API latency by 40%"
            :class="nameError ? 'border-destructive focus-visible:ring-destructive' : ''"
            @input="nameError = false"
          />
          <p v-if="nameError" class="text-xs text-destructive">Title is required.</p>
        </div>

        <!-- Description -->
        <div class="flex flex-col gap-1.5">
          <Label for="description">What was the impact?</Label>
          <Textarea
            id="description"
            v-model="form.description"
            placeholder="e.g. P95 latency dropped from 800ms to 480ms, improving checkout conversion"
            class="resize-none"
            rows="3"
          />
          <p class="text-xs text-muted-foreground">Be specific - numbers make stronger promo cases.</p>
        </div>

        <!-- Type + Status row -->
        <div class="grid grid-cols-2 gap-4">
          <div class="flex flex-col gap-1.5">
            <Label>Type</Label>
            <Select v-model="form.type">
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent>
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
            <Select v-model="form.status">
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="draft">Draft</SelectItem>
                <SelectItem value="in_progress">In Progress</SelectItem>
                <SelectItem value="completed">Completed</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>

        <!-- Completion date -->
        <div v-if="needsDate" class="flex flex-col gap-1.5">
          <Label for="completion_date">Completion date <span class="text-destructive">*</span></Label>
          <Input
            id="completion_date"
            v-model="form.completion_date"
            type="date"
            :class="dateError ? 'border-destructive focus-visible:ring-destructive' : ''"
            @input="dateError = false"
          />
          <p v-if="dateError" class="text-xs text-destructive">Completion date is required when status is completed.</p>
        </div>

        <!-- Career position -->
        <div class="flex flex-col gap-1.5">
          <Label>Career position</Label>
          <Select
            :model-value="form.career_event != null ? String(form.career_event) : 'none'"
            @update:model-value="form.career_event = $event === 'none' ? null : Number($event)"
          >
            <SelectTrigger><SelectValue placeholder="Unassigned" /></SelectTrigger>
            <SelectContent>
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
          <Input id="tags" v-model="form.tags" placeholder="e.g. python, api, performance" />
          <p class="text-xs text-muted-foreground">Comma-separated tags for filtering and search.</p>
        </div>
      </div>

      <div class="px-6 py-4 border-t border-border flex items-center gap-2 shrink-0">
        <Button class="flex-1" @click="save">{{ isNew ? 'Log win' : 'Save changes' }}</Button>
        <Button variant="outline" @click="localOpen = false">Cancel</Button>
      </div>
    </SheetContent>
  </Sheet>
</template>
