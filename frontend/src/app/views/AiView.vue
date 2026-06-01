<script setup>
import { marked } from 'marked'
import { createHighlighter } from 'shiki'
import { ref, computed, nextTick, onMounted } from 'vue'
import { useRoute, useRouter, onBeforeRouteLeave, onBeforeRouteUpdate } from 'vue-router'
import {
  IconArrowUp,
  IconAlertTriangle,
  IconInfoCircle,
  IconRotate,
  IconCopy,
  IconCheck,
  IconPencil,
  IconChevronLeft,
  IconChevronRight,
  IconLock,
} from '@tabler/icons-vue'
import AppSidebar from '@/components/AppSidebar.vue'
import SiteHeader from '@/components/SiteHeader.vue'
import QuotaBanner from '@/components/QuotaBanner.vue'
import { SidebarInset, SidebarProvider } from '@/components/ui/sidebar'
import { Button } from '@/components/ui/button'
import { ScrollArea } from '@/components/ui/scroll-area'
import { useAiStore } from '@/app/stores/ai'
import { useAuthStore } from '@/app/stores/auth'
import { Metric, useQuotasStore } from '@/app/stores/quotas'
import { isForbidden } from '@/app/lib/api'
import { copyToClipboard } from '@/app/lib/clipboard'
import { Feature } from '@/app/lib/features'

// ─── Markdown rendering ───────────────────────────────────────────────────────

let highlighter = null

marked.use({
  gfm: true,
  breaks: true,
  renderer: {
    code({ text, lang }) {
      if (highlighter) {
        const language = lang && highlighter.getLoadedLanguages().includes(lang) ? lang : 'text'
        return highlighter.codeToHtml(text, { lang: language, theme: 'vesper' })
      }
      return `<pre class="code-block"><code>${text}</code></pre>`
    },
  },
})

createHighlighter({
  themes: ['vesper'],
  langs: ['javascript', 'typescript', 'python', 'bash', 'json', 'yaml', 'sql', 'css', 'html', 'vue'],
}).then((h) => {
  highlighter = h
})

function renderContent(text) {
  return marked.parse(text)
}

// ─── Animation state ──────────────────────────────────────────────────────────
// 'fusing' → 'exploding' → 'ready'

const animState = ref('fusing')

// ─── Store & route ────────────────────────────────────────────────────────────

const aiStore = useAiStore()
const auth = useAuthStore()
const quotas = useQuotasStore()
const route = useRoute()
const router = useRouter()

const canUseAI = computed(() => auth.hasFeature(Feature.CHAT_WITH_AI))
const showPaywall = computed(() => !canUseAI.value && !route.params.chatId)
const lockedChat = computed(() => !canUseAI.value && !!route.params.chatId)
const aiQuota = computed(() => quotas.get(Metric.AI_GENERATIONS))
const aiQuotaExhausted = computed(() => !!aiQuota.value && aiQuota.value.is_exhausted)

// ─── Chat state ───────────────────────────────────────────────────────────────

const messages = ref([])
const input = ref('')
const isThinking = ref(false)
const isStreaming = ref(false)
const streamError = ref(null)
const messagesEnd = ref(null)
const textarea = ref(null)

const editingMsgId = ref(null)
const editDraft = ref('')
const editOriginal = ref('')
const isNavigating = ref(false)
const copiedMsgId = ref(null)

let abortController = null

const suggestions = [
  { label: 'Write my Q2 performance summary', icon: '✍️' },
  { label: 'Quantify the impact of my achievements', icon: '📊' },
  { label: 'Help me frame a promotion case', icon: '🚀' },
  { label: 'Turn my wins into bullet points', icon: '⚡' },
  { label: 'What skills should I highlight?', icon: '🎯' },
  { label: 'Draft a brag document for my manager', icon: '📝' },
]

// true when user message is persisted in DB but has no AI reply yet
const retryable = ref(false)

// index of the last user message in the messages array (-1 if none)
const lastUserMsgIndex = computed(() => {
  for (let i = messages.value.length - 1; i >= 0; i--) {
    if (messages.value[i].role === 'user') return i
  }
  return -1
})

const isEmpty = computed(() => messages.value.length === 0 && !isThinking.value && !isNavigating.value)

// ─── Lifecycle ────────────────────────────────────────────────────────────────

onMounted(() => {
  const chatId = route.params.chatId
  if (chatId) {
    animState.value = 'ready'
    loadChatFromRoute(chatId)
  } else {
    setTimeout(() => {
      animState.value = 'exploding'
    }, 2200)
    setTimeout(() => {
      animState.value = 'ready'
    }, 2900)
  }
  textarea.value?.focus()
  quotas.fetch()
})

// Handles param changes on the same route (chat switches and new-chat URL update)
onBeforeRouteUpdate(async (to) => {
  // Skip reload if the store already has this chat active (we just created it)
  if (aiStore.activeChatId === to.params.chatId) return
  await loadChatFromRoute(to.params.chatId)
})

// Clear active chat highlight when leaving the promote section
onBeforeRouteLeave(() => {
  aiStore.activeChatId = null
})

async function loadChatFromRoute(chatId) {
  streamError.value = null
  retryable.value = false
  messages.value = []
  if (chatId) {
    aiStore.activeChatId = chatId
    try {
      const chat = await aiStore.loadChat(chatId)
      messages.value = chat.messages ?? []
      if (chat.messages?.at(-1)?.role === 'user') {
        retryable.value = true
        streamError.value = "The AI didn't respond to your last message."
      }
      await scrollToBottom()
    } catch {
      streamError.value = 'Failed to load chat.'
    }
  } else {
    aiStore.activeChatId = null
  }
}

// ─── Scroll & resize ──────────────────────────────────────────────────────────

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

// ─── Shared streaming helpers ─────────────────────────────────────────────────

async function startStream(storeFetchFn) {
  isThinking.value = true
  abortController = new AbortController()

  let response
  try {
    response = await storeFetchFn(abortController.signal)
  } catch (e) {
    isThinking.value = false
    abortController = null
    if (e.name !== 'AbortError') streamError.value = 'Connection error. Please try again.'
    return null
  }

  if (!response.ok) {
    isThinking.value = false
    abortController = null
    streamError.value =
      response.status === 403 ? 'Upgrade your plan to use AI features.' : 'AI service error. Please try again.'
    return null
  }

  return response
}

async function consumeStreamResponse(response, userMsgIndex = -1) {
  isThinking.value = false
  isStreaming.value = true

  messages.value.push({ role: 'assistant', content: '', id: Date.now() + 1 })
  const assistantMsgIndex = messages.value.length - 1
  await scrollToBottom()

  await consumeSSE(
    response,
    (delta) => {
      messages.value[assistantMsgIndex].content += delta
      scrollToBottom()
    },
    () => {
      retryable.value = false
    },
    (detail) => {
      streamError.value = detail || 'AI service error. Please try again.'
      retryable.value = true
    },
    (meta) => {
      if (meta.message_id !== undefined && userMsgIndex !== -1) {
        messages.value[userMsgIndex] = { ...messages.value[userMsgIndex], id: meta.message_id }
      }
      if (meta.assistant_message_id !== undefined) {
        messages.value[assistantMsgIndex] = { ...messages.value[assistantMsgIndex], id: meta.assistant_message_id }
      }
    },
  )

  isStreaming.value = false
  abortController = null
  await scrollToBottom()
  quotas.fetch()
}

async function consumeSSE(response, onChunk, onDone, onError, onMeta) {
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const parts = buffer.split('\n\n')
      buffer = parts.pop()
      for (const part of parts) {
        if (!part.trim()) continue
        const lines = part.split('\n')
        let eventType = ''
        let dataStr = ''
        for (const line of lines) {
          if (line.startsWith('event: ')) eventType = line.slice(7).trim()
          else if (line.startsWith('data: ')) dataStr = line.slice(6).trim()
        }
        if (!dataStr) continue
        let payload
        try {
          payload = JSON.parse(dataStr)
        } catch {
          continue
        }
        if (eventType === 'chunk') onChunk(payload.delta ?? '')
        else if (eventType === 'meta') onMeta?.(payload)
        else if (eventType === 'done') {
          onDone()
          return
        } else if (eventType === 'error') {
          onError(payload.detail ?? '')
          return
        }
      }
    }
  } catch (e) {
    if (e.name !== 'AbortError') onError('Stream interrupted.')
  } finally {
    reader.releaseLock()
  }
}

// ─── Messaging ────────────────────────────────────────────────────────────────

async function sendMessage(text) {
  const content = (text || input.value).trim()
  if (!content || isThinking.value || isStreaming.value) return

  input.value = ''
  streamError.value = null
  retryable.value = false
  await nextTick()
  if (textarea.value) textarea.value.style.height = 'auto'

  if (!aiStore.activeChatId) {
    try {
      const chat = await aiStore.createChat()
      aiStore.activeChatId = chat.id
      await router.replace({ params: { chatId: chat.id } })
      aiStore.updateChatTitle(chat.id, content.slice(0, 60))
    } catch (e) {
      streamError.value = isForbidden(e)
        ? 'Upgrade your plan to use AI features.'
        : 'Failed to start a chat. Please try again.'
      return
    }
  } else {
    aiStore.updateChatTitle(aiStore.activeChatId, content.slice(0, 60))
  }

  messages.value.push({ role: 'user', content, id: Date.now() })
  const userMsgIndex = messages.value.length - 1
  await scrollToBottom()

  const response = await startStream((signal) => aiStore.streamMessage(aiStore.activeChatId, content, signal))
  if (!response) return
  await consumeStreamResponse(response, userMsgIndex)
}

async function retryMessage() {
  if (!retryable.value || isThinking.value || isStreaming.value) return

  // Remove the failed/partial assistant bubble if streaming had started
  if (messages.value.at(-1)?.role === 'assistant') {
    messages.value.pop()
  }

  let lastUserMsg = messages.value[lastUserMsgIndex.value]
  if (!lastUserMsg) return

  // Optimistic messages use Date.now() as id (> 1e12); reload to get the real DB id
  if (!lastUserMsg.id || lastUserMsg.id > 1e12) {
    try {
      const chat = await aiStore.loadChat(aiStore.activeChatId)
      messages.value = chat.messages ?? []
      lastUserMsg = messages.value[lastUserMsgIndex.value]
      if (!lastUserMsg) return
    } catch {
      streamError.value = 'Failed to reload chat.'
      retryable.value = true
      return
    }
  }

  retryable.value = false
  streamError.value = null
  await scrollToBottom()

  const response = await startStream((signal) => aiStore.streamRetry(aiStore.activeChatId, lastUserMsg.id, signal))
  if (!response) return
  await consumeStreamResponse(response)
}

async function retryFromMessage(msg) {
  if (isThinking.value || isStreaming.value) return

  streamError.value = null
  retryable.value = false

  const msgIndex = messages.value.findIndex((m) => m.id === msg.id)
  if (msgIndex !== -1) {
    messages.value.splice(msgIndex)
  }

  await scrollToBottom()

  const response = await startStream((signal) => aiStore.streamRetry(aiStore.activeChatId, msg.id, signal))
  if (!response) return
  await consumeStreamResponse(response)

  // Silently refresh to get updated branch data and sibling navigation
  try {
    const chat = await aiStore.loadChat(aiStore.activeChatId)
    messages.value = chat.messages ?? []
  } catch {
    // current messages still valid
  }
}

function startEdit(msg) {
  editingMsgId.value = msg.id
  editDraft.value = msg.content
  editOriginal.value = msg.content
  nextTick(() => {
    document.querySelector(`[data-msg-id="${msg.id}"] textarea`)?.focus()
  })
}

function cancelEdit() {
  editingMsgId.value = null
  editDraft.value = ''
  editOriginal.value = ''
}

async function editMessage(msg, newContent) {
  const content = newContent.trim()
  if (!content || isThinking.value || isStreaming.value) return

  const editIndex = messages.value.findIndex((m) => m.id === msg.id)
  if (editIndex === -1) return

  editingMsgId.value = null
  streamError.value = null
  retryable.value = false

  // Optimistically replace content and drop all subsequent messages (new branch)
  messages.value[editIndex] = { ...messages.value[editIndex], content }
  messages.value.splice(editIndex + 1)

  await scrollToBottom()

  const response = await startStream((signal) => aiStore.streamEdit(aiStore.activeChatId, msg.id, content, signal))
  if (!response) return
  await consumeStreamResponse(response, editIndex)
}

async function copyMessage(msg) {
  await copyToClipboard(msg.content)
  copiedMsgId.value = msg.id
  setTimeout(() => {
    copiedMsgId.value = null
  }, 2000)
}

function stopStreaming() {
  abortController?.abort()
  abortController = null
  isStreaming.value = false
  isThinking.value = false
}

async function navigateBranch(msg, delta) {
  if (isNavigating.value || isThinking.value || isStreaming.value) return
  const newIndex = msg.sibling_index + delta
  if (newIndex < 0 || newIndex >= msg.sibling_ids.length) return

  isNavigating.value = true
  try {
    await aiStore.activateBranch(aiStore.activeChatId, msg.sibling_ids[newIndex])
    await loadChatFromRoute(aiStore.activeChatId)
  } catch {
    streamError.value = 'Failed to switch branch.'
  } finally {
    isNavigating.value = false
  }
}

function handleKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    sendMessage()
  }
}
</script>

<template>
  <SidebarProvider>
    <AppSidebar />
    <SidebarInset class="flex flex-col h-svh overflow-hidden">
      <SiteHeader title="AI Career Advisor" />

      <div class="relative flex flex-1 min-h-0 overflow-hidden">
        <!-- ─── Main chat area ──────────────────────────────────── -->
        <div class="flex flex-col flex-1 min-h-0">
          <!-- Empty state -->
          <div v-if="isEmpty" class="flex-1 flex flex-col overflow-y-auto min-h-0">
            <div class="flex flex-col items-center px-4 py-8 m-auto w-full">
              <!-- Bomb + explosion stage -->
              <div class="relative flex items-center justify-center mb-8">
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
                  <div
                    v-for="i in 8"
                    :key="'s' + i"
                    class="spark absolute"
                    :style="`--angle:${(i - 1) * 45 + 15}deg`"
                  />
                </template>

                <!-- Bomb (fusing + exploding entry) -->
                <div
                  v-if="animState !== 'ready'"
                  class="bomb-wrap"
                  :class="animState === 'exploding' ? 'bomb-explode' : 'bomb-idle'"
                >
                  <div class="bomb-body">
                    <div class="bomb-shine" />
                    <div class="fuse-stem" />
                    <svg class="fuse-wire" width="28" height="32" viewBox="0 0 28 32" fill="none">
                      <path
                        d="M14 0 C14 0, 4 8, 14 16 C24 24, 14 32, 14 32"
                        stroke="#8B7355"
                        stroke-width="2.5"
                        stroke-linecap="round"
                        fill="none"
                      />
                    </svg>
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
              <div
                v-if="animState === 'ready'"
                class="suggestions-reveal flex flex-col items-center gap-6 w-full max-w-xl"
              >
                <div class="text-center">
                  <p class="text-base font-semibold tracking-tight">
                    Your AI-powered <span class="text-yellow-400">promotion engine</span>
                  </p>
                  <p class="text-sm text-muted-foreground mt-1">
                    Turn logged wins into compelling cases. Ask anything.
                  </p>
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
                    <span
                      class="text-sm text-muted-foreground group-hover:text-foreground transition-colors leading-snug"
                    >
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
          </div>

          <!-- Messages -->
          <ScrollArea v-else class="flex-1 min-h-0">
            <div class="max-w-3xl mx-auto px-3 md:px-4 py-4 md:py-6 space-y-4 md:space-y-6 pb-8">
              <div
                v-for="(msg, index) in messages"
                :key="msg.id"
                class="message-enter"
                :class="msg.role === 'user' ? 'flex flex-col items-end gap-1' : ''"
              >
                <div
                  class="rounded-2xl text-sm leading-relaxed"
                  :class="
                    msg.role === 'user'
                      ? editingMsgId === msg.id
                        ? 'w-full text-foreground'
                        : 'max-w-[75%] px-4 py-3 bg-yellow-400/10 border border-yellow-400/20 text-foreground rounded-tr-sm'
                      : 'w-full px-4 py-3 text-foreground'
                  "
                  :data-msg-id="msg.id"
                >
                  <!-- User message: edit mode or display mode -->
                  <template v-if="msg.role === 'user'">
                    <template v-if="editingMsgId === msg.id">
                      <div class="flex flex-col gap-2.5 bg-muted/50 border border-border rounded-2xl p-2.5">
                        <!-- Textarea zone -->
                        <textarea
                          v-model="editDraft"
                          rows="4"
                          class="w-full bg-yellow-400/10 border border-yellow-400/20 rounded-xl px-3 py-2 text-sm outline-none resize-none"
                          @keydown.enter.exact.prevent="editMessage(msg, editDraft)"
                          @keydown.esc="cancelEdit"
                        />
                        <!-- Alert + buttons -->
                        <div class="flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-center sm:gap-4">
                          <div class="flex items-start gap-1.5 sm:flex-1">
                            <IconInfoCircle class="size-3.5 shrink-0 mt-0.5 text-muted-foreground/60" />
                            <p class="text-xs text-muted-foreground leading-snug">
                              Editing this message will create a new conversation branch. You can switch between
                              branches using the arrow navigation buttons.
                            </p>
                          </div>
                          <div class="flex gap-2 shrink-0">
                            <Button variant="outline" @click="cancelEdit">Cancel</Button>
                            <Button
                              class="bg-yellow-400 hover:bg-yellow-300 text-black"
                              :disabled="!editDraft.trim() || editDraft.trim() === editOriginal.trim()"
                              @click="editMessage(msg, editDraft)"
                            >
                              Send
                            </Button>
                          </div>
                        </div>
                      </div>
                    </template>
                    <span v-else>{{ msg.content }}</span>
                  </template>

                  <!-- eslint-disable-next-line vue/no-v-html -->
                  <div v-else class="ai-content" v-html="renderContent(msg.content)" />
                </div>

                <!-- Copy + branch nav + retry below assistant messages -->
                <div
                  v-if="msg.role === 'assistant' && msg.content && !isThinking && !isStreaming"
                  class="flex items-center gap-0.5 px-1"
                >
                  <Button
                    variant="ghost"
                    size="icon"
                    class="size-7 text-muted-foreground/40 hover:text-muted-foreground transition-colors"
                    @click="copyMessage(msg)"
                  >
                    <Transition name="copy-icon" mode="out-in">
                      <IconCheck v-if="copiedMsgId === msg.id" class="size-3.5" />
                      <IconCopy v-else class="size-3.5" />
                    </Transition>
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    class="size-7 text-muted-foreground/40 hover:text-muted-foreground transition-colors"
                    @click="retryFromMessage(msg)"
                  >
                    <IconRotate class="size-3.5" />
                  </Button>
                  <template v-if="msg.sibling_ids?.length > 1">
                    <button
                      class="size-7 flex items-center justify-center text-muted-foreground/40 hover:text-muted-foreground transition-colors disabled:opacity-30 disabled:pointer-events-none"
                      :disabled="msg.sibling_index === 0 || isNavigating"
                      @click="navigateBranch(msg, -1)"
                    >
                      <IconChevronLeft class="size-3.5" />
                    </button>
                    <span class="text-xs text-muted-foreground/50 tabular-nums select-none">
                      {{ msg.sibling_index + 1 }}/{{ msg.sibling_ids.length }}
                    </span>
                    <button
                      class="size-7 flex items-center justify-center text-muted-foreground/40 hover:text-muted-foreground transition-colors disabled:opacity-30 disabled:pointer-events-none"
                      :disabled="msg.sibling_index === msg.sibling_ids.length - 1 || isNavigating"
                      @click="navigateBranch(msg, 1)"
                    >
                      <IconChevronRight class="size-3.5" />
                    </button>
                  </template>
                </div>

                <!-- Edit / Retry / branch nav below user messages -->
                <div
                  v-if="msg.role === 'user' && editingMsgId !== msg.id && !isThinking && !isStreaming"
                  class="flex items-center gap-2 px-1"
                >
                  <Button
                    v-if="msg.id < 1e12"
                    variant="ghost"
                    size="icon"
                    class="size-7 text-muted-foreground/40 hover:text-muted-foreground transition-colors"
                    @click="startEdit(msg)"
                  >
                    <IconPencil class="size-3.5" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    class="size-7 text-muted-foreground/40 hover:text-muted-foreground transition-colors"
                    @click="copyMessage(msg)"
                  >
                    <Transition name="copy-icon" mode="out-in">
                      <IconCheck v-if="copiedMsgId === msg.id" class="size-3.5" />
                      <IconCopy v-else class="size-3.5" />
                    </Transition>
                  </Button>
                  <template v-if="msg.sibling_ids?.length > 1">
                    <button
                      class="flex items-center justify-center size-5 text-muted-foreground/40 hover:text-muted-foreground transition-colors disabled:opacity-30 disabled:pointer-events-none"
                      :disabled="msg.sibling_index === 0 || isNavigating"
                      @click="navigateBranch(msg, -1)"
                    >
                      <IconChevronLeft class="size-3" />
                    </button>
                    <span class="text-xs text-muted-foreground/50 tabular-nums select-none">
                      {{ msg.sibling_index + 1 }}/{{ msg.sibling_ids.length }}
                    </span>
                    <button
                      class="flex items-center justify-center size-5 text-muted-foreground/40 hover:text-muted-foreground transition-colors disabled:opacity-30 disabled:pointer-events-none"
                      :disabled="msg.sibling_index === msg.sibling_ids.length - 1 || isNavigating"
                      @click="navigateBranch(msg, 1)"
                    >
                      <IconChevronRight class="size-3" />
                    </button>
                  </template>
                </div>
              </div>

              <!-- Thinking -->
              <div v-if="isThinking" class="message-enter px-4 py-2 flex items-center gap-1">
                <span
                  class="size-1.5 rounded-full bg-muted-foreground/50 animate-bounce"
                  style="animation-delay: 0ms"
                />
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

          <!-- Stream error -->
          <div
            v-if="streamError"
            class="shrink-0 mx-3 md:mx-auto md:max-w-3xl mb-2 flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/8 px-3 py-2 text-xs text-destructive"
          >
            <IconAlertTriangle class="size-3.5 shrink-0" />
            {{ streamError }}
          </div>

          <!-- AI quota banner -->
          <div v-if="aiQuota && !aiQuota.is_unlimited && canUseAI" class="shrink-0 mx-3 md:mx-auto md:max-w-3xl mb-2 w-[calc(100%-1.5rem)] md:w-full">
            <QuotaBanner :quota="aiQuota" threshold="warning" />
          </div>

          <!-- Upgrade banner (existing locked chats) -->
          <div
            v-if="lockedChat"
            class="shrink-0 mx-3 md:mx-auto md:max-w-3xl mb-2 flex items-center justify-between gap-2 rounded-lg border border-yellow-400/30 bg-yellow-400/8 px-3 py-2 text-xs"
          >
            <div class="flex items-center gap-1.5 text-yellow-400/80">
              <IconLock class="size-3.5 shrink-0" />
              Upgrade your plan to continue chatting.
            </div>
            <button
              class="text-yellow-400 font-medium hover:text-yellow-300 transition-colors shrink-0"
              @click="router.push('/billing')"
            >
              Upgrade &rarr;
            </button>
          </div>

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
                  :placeholder="
                    lockedChat
                      ? 'Upgrade your plan to send messages...'
                      : aiQuotaExhausted
                        ? 'AI quota reached. Upgrade to keep going...'
                        : 'Ask anything about your career...'
                  "
                  :disabled="lockedChat || aiQuotaExhausted"
                  class="flex-1 bg-transparent text-sm placeholder:text-muted-foreground resize-none outline-none py-1 max-h-[200px] leading-relaxed disabled:cursor-not-allowed"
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
                    :disabled="!input.trim() || lockedChat || aiQuotaExhausted"
                    @click="sendMessage()"
                  >
                    <IconArrowUp class="size-4" />
                  </Button>
                </div>
              </div>
              <p class="text-[11px] text-muted-foreground/40 text-center mt-2">
                AI responses are based on your logged achievements and career history.
              </p>
            </div>
          </div>
        </div>

        <!-- ─── Paywall overlay ───────────────────────────────────── -->
        <div
          v-if="showPaywall"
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
            <p class="text-base font-semibold tracking-tight">AI Career Advisor</p>
            <p class="text-sm text-muted-foreground mt-1 max-w-xs">
              Upgrade your plan to unlock AI-powered career coaching.
            </p>
          </div>
          <Button class="bg-yellow-400 hover:bg-yellow-300 text-black" @click="router.push('/billing')">
            Upgrade plan
          </Button>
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
.ai-content :deep(hr) {
  margin: 1.5rem 0;
  border: none;
  border-top: 1px solid #52525b66;
}
.ai-content :deep(.shiki),
.ai-content :deep(.code-block) {
  border: 1px solid hsl(var(--border));
  border-radius: 8px;
  padding: 0.75rem 1rem;
  margin: 0.5rem 0;
  overflow-x: auto;
  font-family: 'JetBrains Mono', 'Fira Code', monospace;
  font-size: 0.8rem;
  line-height: 1.6;
}
.ai-content :deep(.shiki code) {
  background: none;
  padding: 0;
  font-size: inherit;
}
.ai-content :deep(.code-block) {
  background: hsl(var(--muted));
  white-space: pre;
}

/* ── Copy icon swap ─────────────────────────────────────────────────────────── */

.copy-icon-enter-active,
.copy-icon-leave-active {
  transition:
    opacity 0.15s ease,
    transform 0.15s ease;
}
.copy-icon-enter-from {
  opacity: 0;
  transform: scale(0.6);
}
.copy-icon-leave-to {
  opacity: 0;
  transform: scale(0.6);
}
</style>
