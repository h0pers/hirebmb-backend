<script setup>
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import { ScrollArea } from '@/components/ui/scroll-area'

const props = defineProps({
  signupUrl: {
    type: String,
    required: true,
  },
})

const chatScript = [
  {
    role: 'user',
    text: 'Write a promotion case for Q1 based on my logged achievements',
  },
  {
    role: 'assistant',
    text: '**Q1 2026 – Senior → Staff Promotion Case**\n\n**Technical Impact**\nMigrated auth to JWT + OAuth2, cutting login errors by **94%** across 50k DAU. Checkout API P95 latency: 800ms → **480ms** on the highest-revenue user flow.\n\n**Business Impact**\nResolved a critical payments bug in **2 hours**, preventing ~$18k MRR loss. Owned root cause and rollout end-to-end — zero escalation required.\n\n**Leadership**\nLed a 6-engineer architecture review; output adopted as the org-wide API standard. Mentored 2 juniors — both shipped production features independently within 3 weeks.',
  },
  {
    role: 'user',
    text: 'Make the leadership section punchier',
  },
  {
    role: 'assistant',
    text: '**Leadership** *(revised)*\n\nOperating above level throughout Q1. Ran a cross-team architecture review with 6 engineers — output is now the org standard for all new services. Built a structured mentorship track for 2 juniors: weekly reviews, explicit goals, blocker removal. Both shipped production features independently within 3 weeks.\n\nThe signal: not just individual output — compounding team throughput.',
  },
]

const fakeHistory = [
  { id: 1, title: 'Q4 2025 self-review' },
  { id: 2, title: 'Salary negotiation prep' },
  { id: 3, title: 'Skills gap analysis' },
]

const scrollAreaRef = ref(null)

let timers = []
let stepIndex = 0
let charIndex = 0
let observer = null
let started = false
const messages = ref([])

function t(fn, delay) {
  const id = setTimeout(fn, delay)
  timers.push(id)
  return id
}

function clearAll() {
  timers.forEach(clearTimeout)
  timers = []
}

function scrollBottom() {
  nextTick(() => {
    const viewport = scrollAreaRef.value?.$el?.querySelector('[data-slot="scroll-area-viewport"]')
    if (viewport) {
      viewport.scrollTop = viewport.scrollHeight
    }
  })
}

function typeChar(fullText, msgIdx) {
  if (charIndex > fullText.length) return

  messages.value[msgIdx] = {
    ...messages.value[msgIdx],
    text: fullText.slice(0, charIndex),
    typing: charIndex < fullText.length,
  }
  charIndex++
  scrollBottom()

  if (charIndex <= fullText.length) {
    const ch = fullText[charIndex - 1] ?? ''
    const delay = ch === '\n' ? 35 : Math.random() * 14 + 5
    t(() => typeChar(fullText, msgIdx), delay)
  } else {
    messages.value[msgIdx] = { ...messages.value[msgIdx], text: fullText, typing: false }
    stepIndex++
    if (stepIndex < chatScript.length) {
      t(playStep, 1100)
    }
  }
}

function playStep() {
  if (stepIndex >= chatScript.length) return

  const step = chatScript[stepIndex]

  if (step.role === 'user') {
    messages.value.push({ role: 'user', text: step.text, id: stepIndex })
    stepIndex++
    scrollBottom()
    t(playStep, 900)
  } else {
    const msgIdx = messages.value.length
    messages.value.push({ role: 'assistant', text: '', id: stepIndex, typing: true })
    charIndex = 0
    scrollBottom()
    t(() => typeChar(step.text, msgIdx), 1100)
  }
}

function startAnimation() {
  if (started) return
  started = true
  t(playStep, 400)
}

function renderText(raw) {
  if (!raw) return ''
  return raw
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/\*\*(.*?)\*\*/g, '<strong class="text-brand">$1</strong>')
    .replace(/\*(.*?)\*/g, '<em class="text-muted-foreground">$1</em>')
    .replace(/\n\n/g, '<br><br>')
    .replace(/\n/g, '<br>')
}

onMounted(() => {
  const section = document.getElementById('ai-demo')
  if (!section) {
    startAnimation()
    return
  }

  observer = new IntersectionObserver(
    ([entry]) => {
      if (entry.isIntersecting) {
        startAnimation()
        observer.disconnect()
      }
    },
    { threshold: 0.2 },
  )
  observer.observe(section)
})

onUnmounted(() => {
  clearAll()
  observer?.disconnect()
})
</script>

<template>
  <div class="bg-card border border-border rounded-xl overflow-hidden" style="height: 520px">
    <!-- Window chrome -->
    <div class="flex items-center gap-3 px-4 py-3 border-b border-border bg-secondary/30 shrink-0">
      <div class="flex gap-1.5" aria-hidden="true">
        <span class="w-2.5 h-2.5 rounded-full bg-red-500/60"></span>
        <span class="w-2.5 h-2.5 rounded-full bg-yellow-500/60"></span>
        <span class="w-2.5 h-2.5 rounded-full bg-green-500/60"></span>
      </div>
      <span class="text-xs font-mono text-muted-foreground">hirebmb</span>
      <div
        class="ml-auto flex items-center gap-1.5 text-xs text-brand font-semibold bg-brand/10 border border-brand/20 px-3 py-1 rounded-full"
      >
        <span class="inline-block w-1.5 h-1.5 rounded-full bg-brand animate-pulse" aria-hidden="true"></span>
        AI Preview
      </div>
    </div>

    <!-- Body -->
    <div class="flex" style="height: calc(520px - 41px)">
      <!-- Sidebar -->
      <div class="hidden md:flex flex-col w-48 shrink-0 border-r border-border bg-secondary/10">
        <div class="p-2.5 border-b border-border">
          <a
            :href="signupUrl"
            class="w-full flex items-center gap-2 text-xs font-medium text-muted-foreground hover:text-foreground bg-secondary/30 hover:bg-secondary/60 border border-border rounded-lg px-3 py-2 transition-colors"
          >
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="12"
              height="12"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2.5"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path d="M12 5v14M5 12h14" />
            </svg>
            New chat
          </a>
        </div>

        <div class="flex-1 overflow-hidden px-2 py-3 space-y-0.5">
          <p class="text-[9px] uppercase tracking-widest text-muted-foreground/40 px-2 pb-1.5 font-semibold">Recent</p>

          <a
            v-for="item in fakeHistory"
            :key="item.id"
            :href="signupUrl"
            class="w-full text-left text-xs text-muted-foreground hover:text-foreground hover:bg-secondary/50 px-2 py-2 rounded-md truncate transition-colors block"
          >
            {{ item.title }}
          </a>

          <div
            class="w-full text-left text-xs font-medium text-brand bg-brand/10 border border-brand/20 px-2 py-2 rounded-md truncate"
          >
            Q1 2026 promotion case
          </div>
        </div>
      </div>

      <!-- Chat column -->
      <div class="flex flex-col flex-1 min-w-0">
        <!-- Chat header -->
        <div class="flex items-center gap-2.5 px-4 py-2.5 border-b border-border bg-secondary/5 shrink-0">
          <div
            class="w-6 h-6 rounded-full bg-brand/20 border border-brand/30 flex items-center justify-center shrink-0"
            aria-hidden="true"
          >
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="12"
              height="12"
              viewBox="0 0 24 24"
              fill="currentColor"
              class="text-brand"
            >
              <path d="M12 2L9.1 8.6 2 9.3l5 4.9-1.2 7L12 17.8l6.2 3.4-1.2-7 5-4.9-7.1-.7z" />
            </svg>
          </div>
          <span class="text-xs font-semibold text-foreground">Career Advisor</span>
          <span class="ml-auto text-[10px] text-muted-foreground/50 font-mono hidden sm:block"
            >24 achievements in context</span
          >
        </div>

        <!-- Messages -->
        <div class="flex-1 min-h-0">
          <ScrollArea ref="scrollAreaRef" class="h-full">
            <div class="px-4 py-4 space-y-5" aria-label="Chat messages" aria-live="polite">
              <template v-for="msg in messages" :key="msg.id">
                <!-- User bubble -->
                <div v-if="msg.role === 'user'" class="flex justify-end">
                  <div
                    class="max-w-xs sm:max-w-sm bg-secondary/60 border border-border rounded-2xl rounded-br-sm px-4 py-2.5 text-sm text-foreground leading-relaxed"
                  >
                    {{ msg.text }}
                  </div>
                </div>

                <!-- AI message -->
                <div v-else class="flex gap-3">
                  <div
                    class="w-7 h-7 rounded-full bg-brand/20 border border-brand/30 flex items-center justify-center shrink-0 mt-0.5"
                    aria-hidden="true"
                  >
                    <svg
                      xmlns="http://www.w3.org/2000/svg"
                      width="12"
                      height="12"
                      viewBox="0 0 24 24"
                      fill="currentColor"
                      class="text-brand"
                    >
                      <path d="M12 2L9.1 8.6 2 9.3l5 4.9-1.2 7L12 17.8l6.2 3.4-1.2-7 5-4.9-7.1-.7z" />
                    </svg>
                  </div>
                  <div class="flex-1 text-sm text-foreground leading-relaxed pt-0.5">
                    <div v-if="msg.typing && !msg.text" class="flex items-center gap-1 h-5" aria-label="AI is typing">
                      <span
                        class="w-1.5 h-1.5 rounded-full bg-muted-foreground/50 animate-bounce"
                        style="animation-delay: 0ms"
                        aria-hidden="true"
                      ></span>
                      <span
                        class="w-1.5 h-1.5 rounded-full bg-muted-foreground/50 animate-bounce"
                        style="animation-delay: 160ms"
                        aria-hidden="true"
                      ></span>
                      <span
                        class="w-1.5 h-1.5 rounded-full bg-muted-foreground/50 animate-bounce"
                        style="animation-delay: 320ms"
                        aria-hidden="true"
                      ></span>
                    </div>
                    <!-- eslint-disable-next-line vue/no-v-html -->
                    <span v-if="msg.text" v-html="renderText(msg.text)"></span>
                    <span
                      v-if="msg.typing && msg.text"
                      class="inline-block w-0.5 h-4 bg-brand/80 ml-0.5 align-middle animate-pulse"
                      aria-hidden="true"
                    ></span>
                  </div>
                </div>
              </template>
            </div>
          </ScrollArea>
        </div>

        <!-- Input -->
        <div class="px-3 pb-3 pt-2 border-t border-border shrink-0">
          <a
            :href="signupUrl"
            class="flex items-center gap-3 bg-secondary/20 hover:bg-secondary/30 border border-border hover:border-brand/30 rounded-xl px-4 py-3 transition-all group"
            aria-label="Sign up to chat with your Career Advisor"
          >
            <span class="flex-1 text-sm text-muted-foreground/40 select-none">Ask your career advisor...</span>
            <span
              class="text-xs font-semibold text-brand opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap hidden sm:block"
            >
              Sign up to chat →
            </span>
            <div
              class="w-7 h-7 rounded-lg bg-secondary/50 group-hover:bg-brand/20 border border-border group-hover:border-brand/30 flex items-center justify-center shrink-0 transition-colors"
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                width="14"
                height="14"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2.5"
                stroke-linecap="round"
                stroke-linejoin="round"
                class="text-muted-foreground/50 group-hover:text-brand transition-colors"
                aria-hidden="true"
              >
                <path d="M12 19V5M5 12l7-7 7 7" />
              </svg>
            </div>
          </a>
          <p class="text-center text-[10px] text-muted-foreground/30 mt-2 pb-1">
            Interactive preview —
            <a :href="signupUrl" class="text-brand/60 hover:text-brand transition-colors underline underline-offset-2"
              >sign up</a
            >
            to use the real thing
          </p>
        </div>
      </div>
    </div>
  </div>
</template>
