<script setup>
import { computed } from 'vue'
import {
  IconEdit,
  IconCopy,
  IconTrash,
  IconCheck,
  IconClock,
  IconPlayerPlay,
  IconGripVertical,
} from '@tabler/icons-vue'
import { Button } from '@/components/ui/button'

const props = defineProps({
  achievement: { type: Object, required: true },
  variant: { type: String, default: 'default' }, // 'default' | 'nested'
})

const isNested = computed(() => props.variant === 'nested')

const emit = defineEmits(['edit', 'delete', 'duplicate'])

const typeColors = {
  skill: '#60a5fa',
  project: '#fb923c',
  cert: '#c084fc',
  event: '#22d3ee',
  milestone: '#4ade80',
  other: '#71717a',
}

const typeText = {
  skill: 'text-blue-400',
  project: 'text-orange-400',
  cert: 'text-purple-400',
  event: 'text-cyan-400',
  milestone: 'text-green-400',
  other: 'text-zinc-400',
}

const typeDot = {
  skill: 'bg-blue-400',
  project: 'bg-orange-400',
  cert: 'bg-purple-400',
  event: 'bg-cyan-400',
  milestone: 'bg-green-400',
  other: 'bg-zinc-400',
}

const typeLabels = {
  skill: 'Skill',
  project: 'Project',
  cert: 'Certification',
  event: 'Community & Events',
  milestone: 'Milestone',
  other: 'Other',
}

const accent = computed(() => typeColors[props.achievement.type] || '#71717a')
const textColor = computed(() => typeText[props.achievement.type] || 'text-zinc-400')
const dotColor = computed(() => typeDot[props.achievement.type] || 'bg-zinc-400')
const typeLabel = computed(
  () => typeLabels[props.achievement.type] || props.achievement.type_label || props.achievement.type,
)

const isCompleted = computed(() => props.achievement.status === 'completed')
const isInProgress = computed(() => props.achievement.status === 'in_progress')

const formattedDate = computed(() => {
  if (!props.achievement.completion_date) return null
  const d = new Date(props.achievement.completion_date + 'T00:00:00')
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
})
</script>

<template>
  <div
    class="relative max-w-2xl w-full overflow-hidden group/card cursor-grab active:cursor-grabbing transition-all duration-200"
    :class="
      isNested
        ? 'bg-secondary/30 rounded-lg border border-white/[0.05] hover:bg-secondary/50 hover:border-white/[0.1]'
        : 'bg-secondary/60 border border-white/[0.08] rounded-xl shadow-sm hover:shadow-md hover:border-white/[0.14]'
    "
  >
    <!-- Left accent border (standalone only) -->
    <div v-if="!isNested" class="absolute left-0 top-0 bottom-0 w-[3px]" :style="{ background: accent }" />

    <!-- Drag grip indicator — right edge, always visible -->
    <div
      class="absolute right-2 top-1/2 -translate-y-1/2 opacity-30 group-hover/card:opacity-70 transition-opacity pointer-events-none select-none text-muted-foreground"
    >
      <IconGripVertical class="size-4" />
    </div>

    <!-- Clickable main content -->
    <div
      class="cursor-grab active:cursor-grabbing"
      :class="isNested ? 'pl-3.5 pr-3.5 pt-3 pb-3' : 'pl-5 pr-5 pt-4 pb-4'"
      @click="emit('edit', achievement)"
    >
      <!-- Meta row: type · date · status -->
      <div class="flex items-center gap-2 mb-3">
        <span class="inline-flex items-center gap-1.5 text-xs font-medium" :class="textColor">
          <span class="size-1.5 rounded-full shrink-0" :class="dotColor" />
          {{ typeLabel }}
        </span>
        <template v-if="formattedDate">
          <span class="text-muted-foreground/30 select-none">·</span>
          <span class="text-xs text-muted-foreground">{{ formattedDate }}</span>
        </template>
        <span v-if="isCompleted" class="ml-auto inline-flex items-center gap-1 text-xs text-emerald-400">
          <IconCheck class="size-3" />
          Done
        </span>
        <span v-else-if="isInProgress" class="ml-auto inline-flex items-center gap-1 text-xs text-blue-400">
          <IconPlayerPlay class="size-3" />
          In Progress
        </span>
        <span v-else class="ml-auto inline-flex items-center gap-1 text-xs text-muted-foreground/60">
          <IconClock class="size-3" />
          Draft
        </span>
      </div>

      <!-- Title -->
      <h2
        class="font-semibold tracking-tight leading-snug"
        :class="isNested ? 'text-sm mb-2' : 'text-lg mb-3'"
      >
        {{ achievement.name }}
      </h2>

      <!-- Description / impact -->
      <div v-if="achievement.description" class="border-l-2 pl-3" :style="{ borderColor: accent + '55' }">
        <p class="text-[13px] text-foreground/70 leading-relaxed">{{ achievement.description }}</p>
      </div>

      <!-- Tags -->
      <div v-if="achievement.tags?.length" class="flex flex-wrap gap-1.5 mt-3">
        <span
          v-for="tag in achievement.tags"
          :key="tag"
          class="text-[11px] px-1.5 py-0.5 rounded bg-white/[0.06] text-muted-foreground"
        >
          #{{ tag }}
        </span>
      </div>
    </div>

    <!-- Actions footer (hidden during drag via data-dnd-hide) -->
    <div
      data-dnd-hide
      class="flex items-center gap-0.5 border-t"
      :class="isNested ? 'px-3 py-1.5 border-white/[0.04]' : 'px-4 py-2 border-white/[0.06]'"
    >
      <Button
        variant="ghost"
        size="sm"
        class="h-7 px-2 text-xs text-muted-foreground/60 hover:text-foreground gap-1.5"
        @click.stop="emit('edit', achievement)"
      >
        <IconEdit class="size-3.5" />
        Edit
      </Button>
      <Button
        variant="ghost"
        size="sm"
        class="h-7 px-2 text-xs text-muted-foreground/60 hover:text-foreground gap-1.5"
        @click.stop="emit('duplicate', achievement)"
      >
        <IconCopy class="size-3.5" />
        Duplicate
      </Button>
      <Button
        variant="ghost"
        size="sm"
        class="h-7 px-2 text-xs text-muted-foreground/60 hover:text-destructive gap-1.5 ml-auto"
        @click.stop="emit('delete', achievement.id)"
      >
        <IconTrash class="size-3.5" />
        Delete
      </Button>
    </div>
  </div>
</template>
