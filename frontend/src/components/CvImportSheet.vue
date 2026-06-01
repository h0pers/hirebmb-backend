<script setup>
import { ref, computed, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useDropZone } from '@vueuse/core'
import {
  IconBriefcase,
  IconCheck,
  IconCode,
  IconFileText,
  IconGitBranch,
  IconHeart,
  IconLoader2,
  IconLock,
  IconSchool,
  IconUpload,
  IconX,
} from '@tabler/icons-vue'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import QuotaBanner from '@/components/QuotaBanner.vue'
import { api } from '@/app/lib/api.js'
import { fmtDate } from '@/app/lib/date.js'
import { useAuthStore } from '@/app/stores/auth'
import { Metric, useQuotasStore } from '@/app/stores/quotas'
import { Feature } from '@/app/lib/features.js'

const auth = useAuthStore()
const router = useRouter()
const quotas = useQuotasStore()
const canParseCV = computed(() => auth.hasFeature(Feature.IMPORT_CV))
const cvQuota = computed(() => quotas.get(Metric.CV_IMPORTS))

const props = defineProps({
  open: { type: Boolean, required: true },
})

const emit = defineEmits(['update:open', 'imported'])

const localOpen = computed({
  get: () => props.open,
  set: (val) => emit('update:open', val),
})

const step = ref('upload') // 'upload' | 'review' | 'done'
const file = ref(null)
const loading = ref(false)
const error = ref(null)
const parseAbort = ref(null)
const parseResult = ref(null)
const selectedEvents = ref(new Set())
const selectedAchievements = ref(new Set()) // keys: "e{evIdx}_a{achIdx}" | "u{achIdx}"
const importing = ref(false)
const importedCount = ref(0)

const dropZoneRef = ref(null)
const fileInputRef = ref(null)
const { isOverDropZone } = useDropZone(dropZoneRef, {
  onDrop(files) {
    if (loading.value) return
    const dropped = files?.[0] ?? null
    if (dropped && dropped.type !== 'application/pdf') {
      error.value = 'Only PDF files are supported.'
      return
    }
    file.value = dropped
    error.value = null
  },
})

function reset() {
  parseAbort.value?.abort()
  parseAbort.value = null
  step.value = 'upload'
  file.value = null
  loading.value = false
  error.value = null
  parseResult.value = null
  selectedEvents.value = new Set()
  selectedAchievements.value = new Set()
  importing.value = false
  importedCount.value = 0
}

watch(
  () => props.open,
  (val) => {
    if (!val && step.value === 'done') reset()
  },
)

function onFileChange(e) {
  file.value = e.target.files[0] ?? null
  error.value = null
}

function clearSelectedFile() {
  file.value = null
  error.value = null
}

async function upload() {
  if (!file.value) return
  parseAbort.value?.abort()
  const controller = new AbortController()
  parseAbort.value = controller
  loading.value = true
  error.value = null
  try {
    const formData = new FormData()
    formData.append('file', file.value)
    const result = await api.postForm('/tracker/cv/parse/', formData, controller.signal)
    if (controller.signal.aborted) return
    parseResult.value = result
    selectedEvents.value = new Set(result.career_events.map((_, i) => i))
    selectedAchievements.value = new Set([
      ...result.career_events.flatMap((ev, ei) => ev.achievements.map((_, ai) => `e${ei}_a${ai}`)),
      ...result.unassigned_achievements.map((_, i) => `u${i}`),
    ])
    step.value = 'review'
  } catch (e) {
    if (controller.signal.aborted) return
    error.value = e.data?.file?.[0] ?? 'Failed to parse CV. Please try again.'
  } finally {
    loading.value = false
    parseAbort.value = null
  }
}

function eventCheckState(i) {
  const ev = parseResult.value.career_events[i]
  const eventSelected = selectedEvents.value.has(i)
  if (!ev.achievements.length) return eventSelected ? 'checked' : 'unchecked'
  const selectedCount = ev.achievements.filter((_, ai) => selectedAchievements.value.has(`e${i}_a${ai}`)).length
  if (eventSelected && selectedCount === ev.achievements.length) return 'checked'
  if (!eventSelected && selectedCount === 0) return 'unchecked'
  return 'indeterminate'
}

function toggleEvent(i) {
  const ev = parseResult.value.career_events[i]
  if (eventCheckState(i) === 'checked') {
    selectedEvents.value.delete(i)
    ev.achievements.forEach((_, ai) => selectedAchievements.value.delete(`e${i}_a${ai}`))
  } else {
    selectedEvents.value.add(i)
    ev.achievements.forEach((_, ai) => selectedAchievements.value.add(`e${i}_a${ai}`))
  }
}

function toggleAchievement(key) {
  if (selectedAchievements.value.has(key)) {
    selectedAchievements.value.delete(key)
  } else {
    selectedAchievements.value.add(key)
  }
}

const totalSelected = computed(() => selectedEvents.value.size + selectedAchievements.value.size)

const EVENT_TYPE_CLASSES = {
  job: 'bg-blue-500/10 text-blue-500',
  education: 'bg-emerald-500/10 text-emerald-500',
  freelance: 'bg-orange-500/10 text-orange-500',
  volunteer: 'bg-purple-500/10 text-purple-500',
  other: 'bg-secondary text-secondary-foreground',
}

const EVENT_TYPE_ICONS = {
  job: IconBriefcase,
  education: IconSchool,
  freelance: IconCode,
  volunteer: IconHeart,
  other: IconGitBranch,
}

const ACH_TYPE_CLASSES = {
  skill: 'bg-blue-500/10 text-blue-500',
  project: 'bg-emerald-500/10 text-emerald-500',
  cert: 'bg-amber-500/10 text-amber-500',
  event: 'bg-purple-500/10 text-purple-500',
  milestone: 'bg-rose-500/10 text-rose-500',
  other: 'bg-secondary text-secondary-foreground',
}

async function importSelected() {
  importing.value = true
  error.value = null
  try {
    const mapAchievement = (a) => ({
      name: a.name,
      description: a.description,
      type: a.type,
      status: a.status,
      tags: a.tags,
      completion_date: a.completion_date ?? null,
    })

    const payload = {
      career_events: parseResult.value.career_events
        .map((ev, ei) => {
          if (!selectedEvents.value.has(ei)) return null
          return {
            title: ev.title,
            organization: ev.organization,
            type: ev.type,
            start_date: ev.start_date,
            end_date: ev.end_date ?? null,
            achievements: ev.achievements
              .filter((_, ai) => selectedAchievements.value.has(`e${ei}_a${ai}`))
              .map(mapAchievement),
          }
        })
        .filter(Boolean),
      unassigned_achievements: parseResult.value.unassigned_achievements
        .filter((_, i) => selectedAchievements.value.has(`u${i}`))
        .map(mapAchievement),
    }

    const result = await api.post('/tracker/cv/import/', payload)
    importedCount.value = result.imported
    step.value = 'done'
    emit('imported')
    quotas.fetch()
  } catch (e) {
    error.value = e.data?.detail ?? 'Import failed. Please try again.'
  } finally {
    importing.value = false
  }
}
</script>

<template>
  <Sheet v-model:open="localOpen">
    <SheetContent class="w-full sm:max-w-lg flex flex-col gap-0 p-0">
      <SheetHeader class="px-6 pt-6 pb-4 border-b border-border">
        <SheetTitle>Import from CV</SheetTitle>
        <SheetDescription>
          Upload your CV and we'll extract your career history and achievements automatically.
        </SheetDescription>
      </SheetHeader>

      <!-- Upload step -->
      <template v-if="step === 'upload'">
        <div class="flex-1 flex flex-col px-6 py-6 gap-6 relative overflow-hidden">
          <QuotaBanner v-if="canParseCV && cvQuota && !cvQuota.is_unlimited" :quota="cvQuota" threshold="warning" />
          <div
            ref="dropZoneRef"
            class="group relative flex flex-col items-center justify-center gap-3 border-2 border-dashed rounded-xl p-10 transition-colors cursor-pointer"
            :class="
              loading
                ? 'border-border hover:border-destructive/50 hover:bg-destructive/5'
                : isOverDropZone
                  ? 'border-primary bg-primary/10'
                  : file
                    ? 'border-primary/50 bg-primary/5 hover:border-primary/50 hover:bg-primary/5'
                    : 'border-border hover:border-primary/50 hover:bg-primary/5'
            "
            @click="loading ? reset() : fileInputRef?.click()"
          >
            <input ref="fileInputRef" type="file" accept=".pdf" class="sr-only" @change="onFileChange" />
            <button
              v-if="file && !loading"
              type="button"
              class="absolute -top-3 -right-3 size-6 rounded-full bg-background border border-border text-destructive hover:bg-destructive hover:text-destructive-foreground hover:border-destructive transition-colors flex items-center justify-center"
              @click.stop="clearSelectedFile"
            >
              <IconX class="size-3.5" />
            </button>
            <template v-if="loading">
              <IconLoader2 class="size-8 text-primary animate-spin group-hover:hidden" />
              <IconX class="size-8 text-destructive hidden group-hover:block" />
            </template>
            <IconFileText v-else-if="file" class="size-8 text-primary" />
            <IconUpload v-else class="size-8 text-muted-foreground" />
            <div class="text-center">
              <p class="text-sm font-medium" :class="loading ? 'group-hover:text-destructive' : ''">
                {{ loading ? 'Parsing CV…' : file ? file.name : 'Click or drop PDF here' }}
              </p>
              <p class="text-xs text-muted-foreground mt-1">
                <span v-if="loading" class="group-hover:hidden">This may take a moment</span>
                <span v-if="loading" class="hidden group-hover:inline text-destructive">Click to cancel and reset</span>
                <span v-if="!loading">{{ 'PDF only · max 5 MB' }}</span>
              </p>
            </div>
            <span v-if="loading" class="text-xs text-destructive underline underline-offset-2">Cancel</span>
            <span v-else class="text-xs text-primary underline underline-offset-2">{{
              file ? 'Replace file' : 'Browse file'
            }}</span>
          </div>

          <p v-if="error" class="text-sm text-destructive">{{ error }}</p>

          <!-- Paywall overlay -->
          <div
            v-if="!canParseCV"
            class="absolute inset-0 backdrop-blur-sm bg-background/30 flex flex-col items-center justify-center gap-5 p-8 text-center"
          >
            <div class="relative">
              <div
                class="size-16 rounded-2xl bg-yellow-400/10 border border-yellow-400/20 flex items-center justify-center"
              >
                <IconLock class="size-7 text-yellow-400" />
              </div>
              <div class="absolute -inset-2 rounded-3xl bg-yellow-400/8 blur-xl -z-10" />
            </div>
            <div>
              <p class="text-base font-semibold tracking-tight">CV Import</p>
              <p class="text-sm text-muted-foreground mt-1 max-w-xs">
                Upgrade your plan to import your career history from a CV.
              </p>
            </div>
            <Button class="bg-yellow-400 hover:bg-yellow-300 text-black" @click="router.push('/billing')">
              Upgrade plan
            </Button>
          </div>
        </div>

        <div class="px-6 pb-6 flex gap-2">
          <Button
            class="flex-1"
            :disabled="!file || loading || !canParseCV || cvQuota?.is_exhausted"
            @click="upload"
          >
            <IconLoader2 v-if="loading" class="size-4 animate-spin mr-2" />
            {{ loading ? 'Parsing CV…' : 'Parse CV' }}
          </Button>
          <Button variant="outline" @click="localOpen = false">Cancel</Button>
        </div>
      </template>

      <!-- Review step -->
      <div v-else-if="step === 'review'" class="flex-1 flex flex-col overflow-hidden">
        <div class="flex-1 overflow-y-auto px-6 py-5 flex flex-col gap-4">
          <!-- Career events with nested achievements -->
          <div v-for="(ev, ei) in parseResult.career_events" :key="ei" class="flex flex-col">
            <!-- Event header -->
            <label
              class="flex items-start gap-3 p-3 rounded-lg border border-border hover:bg-secondary/30 cursor-pointer transition-colors"
              :class="{ 'border-primary/50 bg-primary/5': eventCheckState(ei) !== 'unchecked' }"
            >
              <input
                type="checkbox"
                class="mt-0.5 accent-primary shrink-0"
                :checked="eventCheckState(ei) === 'checked'"
                :indeterminate="eventCheckState(ei) === 'indeterminate'"
                @change="toggleEvent(ei)"
              />
              <div class="flex-1 min-w-0">
                <div class="flex items-center gap-2 flex-wrap">
                  <span
                    class="inline-flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wider px-1.5 py-0.5 rounded"
                    :class="EVENT_TYPE_CLASSES[ev.type] ?? EVENT_TYPE_CLASSES.other"
                  >
                    <component :is="EVENT_TYPE_ICONS[ev.type] ?? EVENT_TYPE_ICONS.other" class="size-2.5" />
                    {{ ev.type }}
                  </span>
                  <p class="text-sm font-semibold truncate">{{ ev.title }}</p>
                </div>
                <p class="text-xs text-muted-foreground mt-0.5">
                  <span v-if="ev.organization">{{ ev.organization }} · </span>
                  {{ fmtDate(ev.start_date, '%b %Y', 'Unknown') }} – {{ fmtDate(ev.end_date) }}
                </p>
              </div>
            </label>

            <!-- Nested achievements -->
            <div
              v-if="ev.achievements.length"
              class="ml-6 mt-1 pl-4 border-l border-dashed border-border flex flex-col gap-1 pb-1"
            >
              <label
                v-for="(a, ai) in ev.achievements"
                :key="ai"
                class="flex items-start gap-2.5 px-3 py-2 rounded-lg hover:bg-secondary/30 cursor-pointer transition-colors"
                :class="{ 'bg-primary/5': selectedAchievements.has(`e${ei}_a${ai}`) }"
              >
                <input
                  type="checkbox"
                  class="mt-0.5 accent-primary shrink-0"
                  :checked="selectedAchievements.has(`e${ei}_a${ai}`)"
                  @change="toggleAchievement(`e${ei}_a${ai}`)"
                />
                <div class="flex-1 min-w-0">
                  <p class="text-sm font-medium truncate">{{ a.name }}</p>
                  <p v-if="a.description" class="text-xs text-muted-foreground line-clamp-1 mt-0.5">
                    {{ a.description }}
                  </p>
                  <div class="flex items-center gap-1 mt-1 flex-wrap">
                    <span
                      class="text-[10px] font-medium uppercase tracking-wide px-1.5 py-0.5 rounded"
                      :class="ACH_TYPE_CLASSES[a.type] ?? ACH_TYPE_CLASSES.other"
                      >{{ a.type }}</span
                    >
                    <span
                      v-for="tag in a.tags.slice(0, 3)"
                      :key="tag"
                      class="text-[10px] px-1.5 py-0.5 rounded bg-primary/10 text-primary"
                      >{{ tag }}</span
                    >
                  </div>
                </div>
              </label>
            </div>
          </div>

          <!-- Unassigned achievements -->
          <div v-if="parseResult.unassigned_achievements.length" class="flex flex-col gap-2">
            <div class="flex items-center gap-2 pt-1">
              <div class="h-px flex-1 bg-border" />
              <span class="text-[10px] font-semibold uppercase tracking-widest text-muted-foreground/60"
                >Unassigned</span
              >
              <div class="h-px flex-1 bg-border" />
            </div>
            <label
              v-for="(a, i) in parseResult.unassigned_achievements"
              :key="i"
              class="flex items-start gap-3 p-3 rounded-lg border border-border hover:bg-secondary/30 cursor-pointer transition-colors"
              :class="{ 'border-primary/50 bg-primary/5': selectedAchievements.has(`u${i}`) }"
            >
              <input
                type="checkbox"
                class="mt-0.5 accent-primary shrink-0"
                :checked="selectedAchievements.has(`u${i}`)"
                @change="toggleAchievement(`u${i}`)"
              />
              <div class="flex-1 min-w-0">
                <p class="text-sm font-medium">{{ a.name }}</p>
                <p v-if="a.description" class="text-xs text-muted-foreground line-clamp-2 mt-0.5">
                  {{ a.description }}
                </p>
                <div class="flex items-center gap-1 mt-1 flex-wrap">
                  <span
                    class="text-[10px] font-medium uppercase tracking-wide px-1.5 py-0.5 rounded"
                    :class="ACH_TYPE_CLASSES[a.type] ?? ACH_TYPE_CLASSES.other"
                    >{{ a.type }}</span
                  >
                  <span
                    v-for="tag in a.tags.slice(0, 3)"
                    :key="tag"
                    class="text-[10px] px-1.5 py-0.5 rounded bg-primary/10 text-primary"
                    >{{ tag }}</span
                  >
                </div>
              </div>
            </label>
          </div>

          <p v-if="error" class="text-sm text-destructive">{{ error }}</p>
        </div>

        <div class="px-6 py-4 border-t border-border flex items-center gap-2 shrink-0">
          <Button class="flex-1" :disabled="importing || totalSelected === 0" @click="importSelected">
            <IconLoader2 v-if="importing" class="size-4 animate-spin mr-2" />
            {{ importing ? 'Importing…' : `Import ${totalSelected} item${totalSelected === 1 ? '' : 's'}` }}
          </Button>
          <Button variant="outline" @click="reset()">Back</Button>
        </div>
      </div>

      <!-- Done step -->
      <div v-else class="flex-1 flex flex-col items-center justify-center px-6 py-12 gap-4 text-center">
        <div class="size-14 rounded-full bg-emerald-500/10 flex items-center justify-center">
          <IconCheck class="size-7 text-emerald-500" />
        </div>
        <div>
          <p class="text-base font-semibold">Import complete</p>
          <p class="text-sm text-muted-foreground mt-1">
            {{ importedCount }} item{{ importedCount === 1 ? '' : 's' }} added to your profile.
          </p>
        </div>
        <Button class="mt-4" @click="localOpen = false">Done</Button>
      </div>
    </SheetContent>
  </Sheet>
</template>
