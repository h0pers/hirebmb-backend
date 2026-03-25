<script setup>
import { computed } from 'vue'
import { IconBolt, IconSparkles, IconChartBar, IconFileDescription, IconTrophy } from '@tabler/icons-vue'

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
]

const documents = [
  {
    name: 'AI Promotion Writer',
    url: '/promote',
    icon: IconSparkles,
  },
  {
    name: 'Reports',
    url: '/reports',
    icon: IconFileDescription,
  },
  {
    name: 'Export',
    url: '/export',
    icon: IconBolt,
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
