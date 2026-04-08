<script setup>
import { computed } from 'vue'
import { IconSparkles, IconChartBar, IconFileDescription, IconTrophy } from '@tabler/icons-vue'

import NavDocuments from '@/components/NavDocuments.vue'
import NavMain from '@/components/NavMain.vue'
import NavUser from '@/components/NavUser.vue'
import { useAuthStore } from '@/app/stores/auth'
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from '@/components/ui/sidebar'

const store = useAuthStore()

const user = computed(() => ({
  name: store.user?.name || 'User',
  email: store.user?.email || '',
  avatar: '',
}))

const navMain = [
  {
    title: 'Achievements',
    url: '/',
    icon: IconTrophy,
  },
  {
    title: 'Analytics',
    url: '/analytics',
    icon: IconChartBar,
  },
  {
    title: 'Reports',
    url: '/reports',
    icon: IconFileDescription,
  },
]

const documents = [
  {
    name: 'New Chat',
    url: '/promote',
    icon: IconSparkles,
  },
]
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
      <NavDocuments :items="documents" />
    </SidebarContent>
    <SidebarFooter>
      <NavUser :user="user" />
    </SidebarFooter>
  </Sidebar>
</template>
