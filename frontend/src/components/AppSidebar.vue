<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  IconChartBar,
  IconFileDescription,
  IconTrophy,
  IconPlus,
  IconMessage,
  IconTrash,
} from '@tabler/icons-vue'

import NavMain from '@/components/NavMain.vue'
import NavUser from '@/components/NavUser.vue'
import ConfirmDialog from '@/components/ConfirmDialog.vue'
import { useAuthStore } from '@/app/stores/auth'
import { useAiStore } from '@/app/stores/ai'
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  useSidebar,
} from '@/components/ui/sidebar'
import { ScrollArea } from '@/components/ui/scroll-area'

const authStore = useAuthStore()
const aiStore = useAiStore()
const router = useRouter()
const route = useRoute()
const { isMobile, setOpenMobile } = useSidebar()

watch(route, () => {
  if (isMobile.value) setOpenMobile(false)
})

const user = computed(() => ({
  name: authStore.displayName,
  email: authStore.user?.email || '',
  avatar: '',
}))

const navMain = [
  { title: 'Achievements', url: '/', icon: IconTrophy },
  { title: 'Analytics', url: '/analytics', icon: IconChartBar },
  { title: 'Reports', url: '/reports', icon: IconFileDescription },
]

const sentinel = ref(null)
let observer = null

onMounted(() => {
  if (!aiStore.chatsLoaded) aiStore.fetchChats()
})

watch(sentinel, (el) => {
  if (observer) observer.disconnect()
  if (!el) return
  observer = new IntersectionObserver(
    ([entry]) => {
      if (entry.isIntersecting) aiStore.fetchMoreChats()
    },
    { threshold: 0 },
  )
  observer.observe(el)
})

onUnmounted(() => {
  if (observer) observer.disconnect()
})

function startNewChat() {
  aiStore.activeChatId = null
  router.push('/promote')
}

function openChat(id) {
  router.push('/promote/' + id)
}

const deletingId = computed(() => aiStore._deletingId)
const deleteChatTarget = ref(null) // persists during close animation
const deleteChatOpen = ref(false)

function promptDeleteChat(chat, e) {
  e.stopPropagation()
  deleteChatTarget.value = chat
  deleteChatOpen.value = true
}

async function confirmDelete() {
  const chat = deleteChatTarget.value
  if (!chat) return
  aiStore._deletingId = chat.id
  deleteChatOpen.value = false
  try {
    await aiStore.removeChat(chat.id)
  } finally {
    aiStore._deletingId = null
  }
}
</script>

<template>
  <Sidebar collapsible="offcanvas">
    <SidebarHeader>
      <SidebarMenu>
        <SidebarMenuItem>
          <SidebarMenuButton as-child class="data-[slot=sidebar-menu-button]:!p-1.5">
            <a href="/app/">
              <span class="text-base font-semibold">hire<span class="text-yellow-400">bmb</span></span>
            </a>
          </SidebarMenuButton>
        </SidebarMenuItem>
      </SidebarMenu>
    </SidebarHeader>

    <SidebarContent>
      <NavMain :items="navMain" />

      <!-- AI Chat section -->
      <SidebarGroup class="group-data-[collapsible=icon]:hidden flex flex-col flex-1 min-h-0">
        <SidebarGroupLabel>AI Advisor</SidebarGroupLabel>

        <!-- New chat — always visible -->
        <SidebarMenu class="mb-2">
          <SidebarMenuItem>
            <SidebarMenuButton @click="startNewChat">
              <IconPlus class="size-4" />
              <span>New chat</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>

        <div class="h-px bg-sidebar-border -mx-2" />

        <!-- Chat history — scrollable -->
        <ScrollArea class="flex-1 min-h-0 pt-2">
          <SidebarMenu>
            <SidebarMenuItem v-for="chat in aiStore.chats" :key="chat.id">
              <SidebarMenuButton
                class="group/chat"
                :class="aiStore.activeChatId === chat.id ? 'bg-sidebar-accent text-sidebar-accent-foreground' : ''"
                @click="openChat(chat.id)"
              >
                <IconMessage class="size-4 shrink-0 opacity-60" />
                <span class="flex-1 min-w-0 truncate text-xs">{{ chat.title || 'New chat' }}</span>
                <button
                  class="ml-auto hidden group-hover/chat:flex items-center justify-center size-5 rounded hover:bg-destructive/15 hover:text-destructive text-muted-foreground transition-colors"
                  @click="promptDeleteChat(chat, $event)"
                >
                  <IconTrash class="size-3" />
                </button>
              </SidebarMenuButton>
            </SidebarMenuItem>

            <SidebarMenuItem v-if="aiStore.chatsLoading && !aiStore.chatsLoaded">
              <div class="px-2 py-1 space-y-1.5">
                <div v-for="i in 3" :key="i" class="h-7 rounded-md bg-muted/50 animate-pulse" />
              </div>
            </SidebarMenuItem>
          </SidebarMenu>

          <div v-if="aiStore.chatsHasMore" ref="sentinel" class="h-1" />

          <div v-if="aiStore.chatsLoading && aiStore.chatsLoaded" class="px-2 py-1 space-y-1.5">
            <div v-for="i in 3" :key="i" class="h-7 rounded-md bg-muted/50 animate-pulse" />
          </div>
        </ScrollArea>
      </SidebarGroup>
    </SidebarContent>

    <SidebarFooter>
      <NavUser :user="user" />
    </SidebarFooter>
  </Sidebar>

  <ConfirmDialog
    :open="deleteChatOpen"
    title="Delete chat?"
    :description="deleteChatTarget?.title ? `Delete '${deleteChatTarget.title}'? This cannot be undone.` : 'This chat will be permanently deleted.'"
    confirm-label="Delete"
    :loading="!!deletingId"
    @update:open="(v) => (deleteChatOpen = v)"
    @confirm="confirmDelete"
  />
</template>
