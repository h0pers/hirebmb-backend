<script setup>
import DOMPurify from 'dompurify'
import { ref, computed, nextTick, onMounted } from 'vue'
import { IconArrowUp } from '@tabler/icons-vue'
import AppSidebar from '@/components/AppSidebar.vue'
import SiteHeader from '@/components/SiteHeader.vue'
import { SidebarInset, SidebarProvider } from '@/components/ui/sidebar'
import { Button } from '@/components/ui/button'
import { ScrollArea } from '@/components/ui/scroll-area'

// ─── Explosion animation state ────────────────────────────────────────────────
// 'fusing' → 'exploding' → 'ready'

const animState = ref('fusing')

onMounted(() => {
  setTimeout(() => {
    animState.value = 'exploding'
  }, 2200)
  setTimeout(() => {
    animState.value = 'ready'
  }, 2900)
})

// ─── Chat state ───────────────────────────────────────────────────────────────

const messages = ref([])
const input = ref('')
const isThinking = ref(false)
const isStreaming = ref(false)
const messagesEnd = ref(null)
const textarea = ref(null)
let streamController = null

const suggestions = [
  { label: 'Write my Q2 performance summary', icon: '✍️' },
  { label: 'Quantify the impact of my achievements', icon: '📊' },
  { label: 'Help me frame a promotion case', icon: '🚀' },
  { label: 'Turn my wins into bullet points', icon: '⚡' },
  { label: 'What skills should I highlight?', icon: '🎯' },
  { label: 'Draft a brag document for my manager', icon: '📝' },
]

const mockResponses = [
  `Great question. Based on your achievement history, here's how I'd frame this:

**Your strongest signal:** consistent delivery across high-impact projects over the past 6 months.

To build a compelling promotion case, focus on three dimensions:

1. **Scope expansion** — what you own now vs. 12 months ago
2. **Quantified outcomes** — latency reductions, revenue impact, team unblocking
3. **Cross-functional influence** — decisions you shaped outside your direct team

Want me to draft a full narrative using your logged achievements?`,

  `Here's a structured breakdown of your recent wins:

**Technical Impact**
- Reduced API latency by 40% → directly improved checkout conversion
- Led migration to async architecture → unblocked 3 dependent teams

**Scope & Ownership**
- Took ownership of authentication system with zero prior context
- Onboarded 3 junior engineers in Q4

**Quantified Delivery**
- 94% of commitments shipped on time across 2 quarters

This pattern reads as **senior → staff** level. The missing piece is usually *strategic influence* — decisions you shaped before they became tickets. Do you have examples of that?`,

  `I can help you craft that. A strong brag document follows this structure:

\`\`\`
## [Your Name] — Impact Summary [Quarter/Year]

### The short version
One sentence: what you shipped, what it changed.

### Key wins
- [Win 1]: [metric or outcome]
- [Win 2]: [metric or outcome]

### What I learned / grew into
[2–3 sentences on scope expansion]

### What's next
[Signal intent for next level]
\`\`\`

Send me your top 3 achievements and I'll fill this in with real substance.`,

  `Noted. Let me think about framing here.

The most effective promotion cases lead with **business impact**, not technical complexity. Engineers often make the mistake of describing *what* they built. Managers care about *what changed* because of it.

Try this reframe: instead of "I implemented a caching layer", say "I cut infrastructure costs by 23% and eliminated our most common user-facing timeout error."

The former is a task. The latter is a business outcome. Which of your achievements should we reframe first?`,
]

let responseIndex = 0

async function scrollToBottom() {
  await nextTick()
  messagesEnd.value?.scrollIntoView({ behavior: 'smooth' })
}

function autoResize() {
  const el = textarea.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, 200) + 'px'
}

async function sendMessage(text) {
  const content = (text || input.value).trim()
  if (!content || isThinking.value || isStreaming.value) return

  input.value = ''
  await nextTick()
  if (textarea.value) textarea.value.style.height = 'auto'

  messages.value.push({ role: 'user', content, id: Date.now() })
  await scrollToBottom()

  isThinking.value = true
  await scrollToBottom()

  await new Promise((r) => setTimeout(r, 700 + Math.random() * 600))

  isThinking.value = false
  isStreaming.value = true

  const response = mockResponses[responseIndex % mockResponses.length]
  responseIndex++

  messages.value.push({ role: 'assistant', content: '', id: Date.now() + 1 })
  const msgIndex = messages.value.length - 1
  await scrollToBottom()

  let cancelled = false
  streamController = {
    cancel: () => {
      cancelled = true
    },
  }

  for (let i = 0; i < response.length; i += 4) {
    if (cancelled) break
    messages.value[msgIndex].content += response.slice(i, i + 4)
    if (i % 20 === 0) await scrollToBottom()
    await new Promise((r) => setTimeout(r, 16))
  }

  isStreaming.value = false
  streamController = null
  await scrollToBottom()
}

function stopStreaming() {
  streamController?.cancel()
  isStreaming.value = false
  streamController = null
}

function handleKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    sendMessage()
  }
}

function renderContent(text) {
  const html = text
    .replace(/```(\w*)\n?([\s\S]*?)```/g, '<pre class="code-block"><code>$2</code></pre>')
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/^### (.*$)/gm, '<h3>$1</h3>')
    .replace(/^## (.*$)/gm, '<h2>$1</h2>')
    .replace(/^- (.*$)/gm, '<li>$1</li>')
    .replace(/(<li>.*<\/li>\n?)+/g, '<ul>$&</ul>')
    .replace(/\n\n/g, '</p><p>')
    .replace(/\n/g, '<br>')
  return DOMPurify.sanitize(html)
}

const isEmpty = computed(() => messages.value.length === 0)

onMounted(() => {
  textarea.value?.focus()
})
</script>

<template>
  <SidebarProvider>
    <AppSidebar />
    <SidebarInset class="flex flex-col h-svh overflow-hidden">
      <SiteHeader title="AI Promotion Writer" />

      <div class="flex flex-col flex-1 min-h-0">
        <!-- Empty state: outside ScrollArea so h-full works in flex context -->
        <div v-if="isEmpty" class="flex-1 flex flex-col items-center justify-center px-4 pb-20 md:pb-28">
          <!-- Bomb + explosion stage -->
          <div class="relative flex items-center justify-center mb-8" style="width: 160px; height: 160px">
            <!-- Shockwave rings (exploding phase) -->
            <div v-if="animState === 'exploding'" class="absolute inset-0 flex items-center justify-center">
              <div class="shockwave ring-1" />
              <div class="shockwave ring-2" />
              <div class="shockwave ring-3" />
            </div>

            <!-- Explosion flash -->
            <div v-if="animState === 'exploding'" class="flash absolute inset-0 flex items-center justify-center">
              <div class="flash-core" />
            </div>

            <!-- Particles (exploding phase) -->
            <template v-if="animState === 'exploding'">
              <div v-for="i in 12" :key="i" class="particle absolute" :style="`--angle:${(i - 1) * 30}deg`" />
              <div v-for="i in 8" :key="'s' + i" class="spark absolute" :style="`--angle:${(i - 1) * 45 + 15}deg`" />
            </template>

            <!-- Bomb (fusing + exploding entry) -->
            <div
              v-if="animState !== 'ready'"
              class="bomb-wrap"
              :class="animState === 'exploding' ? 'bomb-explode' : 'bomb-idle'"
            >
              <!-- Bomb body -->
              <div class="bomb-body">
                <!-- Shine -->
                <div class="bomb-shine" />
                <!-- Fuse stem -->
                <div class="fuse-stem" />
                <!-- Fuse wire -->
                <svg class="fuse-wire" width="28" height="32" viewBox="0 0 28 32" fill="none">
                  <path
                    d="M14 0 C14 0, 4 8, 14 16 C24 24, 14 32, 14 32"
                    stroke="#8B7355"
                    stroke-width="2.5"
                    stroke-linecap="round"
                    fill="none"
                  />
                </svg>
                <!-- Spark on fuse -->
                <div class="fuse-spark" :class="animState === 'fusing' ? 'spark-travel' : ''" />
              </div>
            </div>

            <!-- Revealed logo (ready phase) -->
            <div v-if="animState === 'ready'" class="logo-reveal flex flex-col items-center gap-2">
              <div class="relative">
                <div
                  class="size-16 rounded-2xl bg-yellow-400/10 border border-yellow-400/20 flex items-center justify-center"
                >
                  <span class="text-2xl font-black tracking-tighter">
                    <span class="text-foreground">hire</span><span class="text-yellow-400">bmb</span>
                  </span>
                </div>
                <div class="absolute -inset-2 rounded-3xl bg-yellow-400/8 blur-xl -z-10" />
              </div>
            </div>
          </div>

          <!-- Caption + suggestions (ready phase) -->
          <div v-if="animState === 'ready'" class="suggestions-reveal flex flex-col items-center gap-6 w-full max-w-xl">
            <div class="text-center">
              <p class="text-base font-semibold tracking-tight">
                Your AI-powered <span class="text-yellow-400">promotion engine</span>
              </p>
              <p class="text-sm text-muted-foreground mt-1">Turn logged wins into compelling cases. Ask anything.</p>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2 w-full">
              <button
                v-for="(s, i) in suggestions"
                :key="s.label"
                class="suggestion-chip flex items-center gap-2.5 text-left px-4 py-3 rounded-xl border border-border bg-card hover:border-yellow-400/40 hover:bg-yellow-400/5 transition-all duration-150 group"
                :style="`animation-delay: ${i * 60}ms`"
                @click="sendMessage(s.label)"
              >
                <span class="text-base shrink-0">{{ s.icon }}</span>
                <span class="text-sm text-muted-foreground group-hover:text-foreground transition-colors leading-snug">
                  {{ s.label }}
                </span>
              </button>
            </div>
          </div>

          <!-- Fusing caption -->
          <p
            v-if="animState === 'fusing'"
            class="text-xs text-muted-foreground/40 mt-2 animate-pulse tracking-widest uppercase"
          >
            Loading...
          </p>
        </div>

        <!-- Messages: in ScrollArea -->
        <ScrollArea v-else class="flex-1 min-h-0">
          <div class="max-w-3xl mx-auto px-3 md:px-4 py-4 md:py-6 space-y-4 md:space-y-6 pb-8">
            <div
              v-for="msg in messages"
              :key="msg.id"
              class="message-enter"
              :class="msg.role === 'user' ? 'flex justify-end' : ''"
            >
              <div
                class="rounded-2xl px-4 py-3 text-sm leading-relaxed"
                :class="
                  msg.role === 'user'
                    ? 'max-w-[75%] bg-yellow-400/10 border border-yellow-400/20 text-foreground rounded-tr-sm'
                    : 'w-full text-foreground'
                "
              >
                <span v-if="msg.role === 'user'">{{ msg.content }}</span>
                <!-- eslint-disable-next-line vue/no-v-html -->
                <div v-else class="ai-content" v-html="renderContent(msg.content)" />
              </div>
            </div>

            <!-- Thinking -->
            <div v-if="isThinking" class="message-enter px-4 py-2 flex items-center gap-1">
              <span class="size-1.5 rounded-full bg-muted-foreground/50 animate-bounce" style="animation-delay: 0ms" />
              <span
                class="size-1.5 rounded-full bg-muted-foreground/50 animate-bounce"
                style="animation-delay: 150ms"
              />
              <span
                class="size-1.5 rounded-full bg-muted-foreground/50 animate-bounce"
                style="animation-delay: 300ms"
              />
            </div>

            <div ref="messagesEnd" />
          </div>
        </ScrollArea>

        <!-- Input -->
        <div class="shrink-0 border-t border-border bg-background/80 backdrop-blur-sm px-3 py-2 md:px-4 md:py-3">
          <div class="max-w-3xl mx-auto">
            <div
              class="flex items-center gap-2 rounded-xl border border-border bg-card px-3 py-2 focus-within:border-yellow-400/40 transition-colors"
            >
              <textarea
                ref="textarea"
                v-model="input"
                rows="1"
                placeholder="Ask anything about your career..."
                class="flex-1 bg-transparent text-sm placeholder:text-muted-foreground resize-none outline-none py-1 max-h-[200px] leading-relaxed"
                @keydown="handleKeydown"
                @input="autoResize"
              />
              <div class="flex items-center gap-1.5 shrink-0 py-1">
                <Button
                  v-if="isThinking || isStreaming"
                  size="icon"
                  variant="outline"
                  class="size-8"
                  @click="stopStreaming"
                >
                  <span class="size-3 rounded-sm bg-current block" />
                </Button>
                <Button
                  v-else
                  size="icon"
                  class="size-8 bg-yellow-400 hover:bg-yellow-300 text-black disabled:opacity-40 transition-transform hover:scale-110 active:scale-95"
                  :disabled="!input.trim()"
                  @click="sendMessage()"
                >
                  <IconArrowUp class="size-4" />
                </Button>
              </div>
            </div>
            <p class="text-[11px] text-muted-foreground/40 text-center mt-2">
              AI responses are illustrative — connect your achievements for personalised advice.
            </p>
          </div>
        </div>
      </div>
    </SidebarInset>
  </SidebarProvider>
</template>

<style scoped>
/* ── Bomb ──────────────────────────────────────────────────────────────────── */

.bomb-wrap {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.bomb-body {
  position: relative;
  width: 72px;
  height: 72px;
  border-radius: 50%;
  background: radial-gradient(circle at 35% 35%, #3a3a3a, #111);
  box-shadow:
    0 0 0 2px #222,
    0 8px 32px rgba(0, 0, 0, 0.6),
    inset 0 -4px 8px rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: flex-start;
  justify-content: center;
}

.bomb-shine {
  position: absolute;
  top: 14px;
  left: 18px;
  width: 20px;
  height: 12px;
  border-radius: 50%;
  background: radial-gradient(ellipse, rgba(255, 255, 255, 0.18) 0%, transparent 80%);
  transform: rotate(-30deg);
}

.fuse-stem {
  position: absolute;
  top: -10px;
  left: 50%;
  transform: translateX(-50%);
  width: 8px;
  height: 12px;
  background: linear-gradient(to bottom, #666, #444);
  border-radius: 3px 3px 0 0;
}

.fuse-wire {
  position: absolute;
  top: -40px;
  left: 50%;
  transform: translateX(-50%);
  pointer-events: none;
}

.fuse-spark {
  position: absolute;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: radial-gradient(circle, #fff 20%, #facc15 50%, #f97316 80%, transparent);
  box-shadow:
    0 0 8px 4px #facc1580,
    0 0 16px 6px #f9731640;
  top: -38px;
  left: 50%;
  transform: translateX(-50%);
  opacity: 0;
}

.spark-travel {
  animation: sparkTravel 2s ease-in forwards;
}

@keyframes sparkTravel {
  0% {
    top: -38px;
    opacity: 0;
    transform: translateX(-50%) scale(0.5);
  }
  5% {
    opacity: 1;
    transform: translateX(-50%) scale(1);
  }
  /* travel along the fuse curve roughly */
  25% {
    top: -28px;
    left: calc(50% - 8px);
    opacity: 1;
  }
  50% {
    top: -20px;
    left: calc(50% + 6px);
    opacity: 1;
  }
  75% {
    top: -14px;
    left: calc(50% - 4px);
    opacity: 1;
  }
  90% {
    top: -11px;
    left: calc(50%);
    opacity: 1;
    transform: translateX(-50%) scale(1.3);
  }
  100% {
    top: -8px;
    left: calc(50%);
    opacity: 0;
    transform: translateX(-50%) scale(2);
  }
}

.bomb-idle {
  animation: bombBob 1.4s ease-in-out infinite;
}

@keyframes bombBob {
  0%,
  100% {
    transform: translateY(0) rotate(-2deg);
  }
  50% {
    transform: translateY(-6px) rotate(2deg);
  }
}

.bomb-explode {
  animation: bombExplode 0.25s ease-in forwards;
}

@keyframes bombExplode {
  0% {
    transform: scale(1);
    opacity: 1;
  }
  40% {
    transform: scale(1.3);
    opacity: 1;
  }
  100% {
    transform: scale(0);
    opacity: 0;
  }
}

/* ── Flash ─────────────────────────────────────────────────────────────────── */

.flash-core {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: white;
  box-shadow: 0 0 0 0 rgba(250, 204, 21, 0.9);
  animation: flashBurst 0.5s ease-out forwards;
}

@keyframes flashBurst {
  0% {
    transform: scale(0);
    opacity: 1;
    box-shadow: 0 0 0 0 rgba(250, 204, 21, 0.9);
  }
  30% {
    transform: scale(6);
    opacity: 1;
    box-shadow: 0 0 40px 30px rgba(249, 115, 22, 0.6);
  }
  70% {
    transform: scale(10);
    opacity: 0.4;
  }
  100% {
    transform: scale(14);
    opacity: 0;
  }
}

/* ── Shockwave rings ────────────────────────────────────────────────────────── */

.shockwave {
  position: absolute;
  border-radius: 50%;
  border: 2px solid rgba(250, 204, 21, 0.7);
  width: 10px;
  height: 10px;
}

.ring-1 {
  animation: ringExpand 0.7s 0.05s ease-out forwards;
}
.ring-2 {
  animation: ringExpand 0.8s 0.15s ease-out forwards;
  border-color: rgba(249, 115, 22, 0.5);
}
.ring-3 {
  animation: ringExpand 0.9s 0.28s ease-out forwards;
  border-color: rgba(239, 68, 68, 0.3);
}

@keyframes ringExpand {
  0% {
    width: 10px;
    height: 10px;
    opacity: 1;
  }
  100% {
    width: 180px;
    height: 180px;
    opacity: 0;
    margin: -85px;
  }
}

/* ── Particles ─────────────────────────────────────────────────────────────── */

.particle {
  width: 10px;
  height: 10px;
  border-radius: 3px;
  background: linear-gradient(135deg, #facc15, #f97316);
  box-shadow: 0 0 6px 2px rgba(250, 204, 21, 0.5);
  animation: particleShoot 0.7s ease-out forwards;
}

@keyframes particleShoot {
  0% {
    transform: rotate(var(--angle)) translateY(0) scale(1);
    opacity: 1;
  }
  60% {
    transform: rotate(var(--angle)) translateY(-70px) scale(0.8);
    opacity: 1;
  }
  100% {
    transform: rotate(var(--angle)) translateY(-110px) scale(0.3);
    opacity: 0;
  }
}

.spark {
  width: 3px;
  height: 14px;
  border-radius: 2px;
  background: linear-gradient(to top, #f97316, #facc15, white);
  animation: sparkShoot 0.6s ease-out forwards;
}

@keyframes sparkShoot {
  0% {
    transform: rotate(var(--angle)) translateY(0) scaleY(1);
    opacity: 1;
  }
  100% {
    transform: rotate(var(--angle)) translateY(-90px) scaleY(0.3);
    opacity: 0;
  }
}

/* ── Revealed state ─────────────────────────────────────────────────────────── */

.logo-reveal {
  animation: popIn 0.4s cubic-bezier(0.34, 1.56, 0.64, 1) forwards;
}

@keyframes popIn {
  0% {
    transform: scale(0.4);
    opacity: 0;
  }
  100% {
    transform: scale(1);
    opacity: 1;
  }
}

.suggestions-reveal {
  animation: fadeUp 0.4s ease-out forwards;
}

@keyframes fadeUp {
  0% {
    opacity: 0;
    transform: translateY(12px);
  }
  100% {
    opacity: 1;
    transform: translateY(0);
  }
}

.suggestion-chip {
  animation: chipIn 0.35s ease-out both;
}

@keyframes chipIn {
  0% {
    opacity: 0;
    transform: translateY(8px);
  }
  100% {
    opacity: 1;
    transform: translateY(0);
  }
}

/* ── Chat messages ──────────────────────────────────────────────────────────── */

.message-enter {
  animation: fadeSlideIn 0.2s ease-out;
}

@keyframes fadeSlideIn {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes cursorBlink {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0;
  }
}

.animate-cursor {
  animation: cursorBlink 0.7s ease-in-out infinite;
}

/* ── AI message content ─────────────────────────────────────────────────────── */

.ai-content :deep(h2) {
  font-size: 0.9rem;
  font-weight: 700;
  margin: 0.75rem 0 0.25rem;
  color: hsl(var(--foreground));
}
.ai-content :deep(h3) {
  font-size: 0.85rem;
  font-weight: 600;
  margin: 0.5rem 0 0.2rem;
  color: hsl(var(--foreground));
}
.ai-content :deep(strong) {
  font-weight: 600;
}
.ai-content :deep(p) {
  margin-bottom: 0.5rem;
}
.ai-content :deep(ul) {
  padding-left: 1.2rem;
  margin: 0.4rem 0;
  list-style: disc;
}
.ai-content :deep(li) {
  margin-bottom: 0.15rem;
}
.ai-content :deep(.code-block) {
  background: hsl(var(--muted));
  border: 1px solid hsl(var(--border));
  border-radius: 8px;
  padding: 0.75rem 1rem;
  margin: 0.5rem 0;
  overflow-x: auto;
  font-family: 'JetBrains Mono', 'Fira Code', monospace;
  font-size: 0.8rem;
  line-height: 1.6;
  white-space: pre;
}
</style>
