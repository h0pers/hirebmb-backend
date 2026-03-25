import { IconBriefcase, IconSchool, IconCode, IconHeart, IconDots } from '@tabler/icons-vue'

export const EVENT_TYPES = {
  job: {
    label: 'Job',
    icon: IconBriefcase,
    color: 'text-blue-400',
    dot: 'bg-blue-400',
    badge: 'bg-blue-400/10 text-blue-400 border-blue-400/20',
  },
  education: {
    label: 'Education',
    icon: IconSchool,
    color: 'text-purple-400',
    dot: 'bg-purple-400',
    badge: 'bg-purple-400/10 text-purple-400 border-purple-400/20',
  },
  freelance: {
    label: 'Freelance',
    icon: IconCode,
    color: 'text-amber-400',
    dot: 'bg-amber-400',
    badge: 'bg-amber-400/10 text-amber-400 border-amber-400/20',
  },
  volunteer: {
    label: 'Volunteer',
    icon: IconHeart,
    color: 'text-green-400',
    dot: 'bg-green-400',
    badge: 'bg-green-400/10 text-green-400 border-green-400/20',
  },
  other: {
    label: 'Other',
    icon: IconDots,
    color: 'text-gray-400',
    dot: 'bg-gray-400',
    badge: 'bg-gray-400/10 text-gray-400 border-gray-400/20',
  },
}

// Pre-computed entries array — avoids Object.entries() on every render
export const EVENT_TYPE_ENTRIES = Object.entries(EVENT_TYPES)
