<script setup>
import { RouterLink } from 'vue-router'
import { Button } from '@/components/ui/button'
import { Separator } from '@/components/ui/separator'
import { SidebarTrigger } from '@/components/ui/sidebar'
import ThemeToggle from '@/components/ThemeToggle.vue'

const props = defineProps({
  title: {
    type: String,
    default: 'Achievements',
  },
})
</script>

<template>
  <header
    class="flex h-(--header-height) shrink-0 items-center gap-2 border-b transition-[width,height] ease-linear group-has-data-[collapsible=icon]/sidebar-wrapper:h-(--header-height)"
  >
    <div class="flex w-full items-center gap-1 px-4 lg:gap-2 lg:px-6">
      <SidebarTrigger class="-ml-1" />
      <Separator orientation="vertical" class="mx-2 data-[orientation=vertical]:h-4" />
      <h1 class="text-base font-medium">
        {{ props.title }}
      </h1>
      <div class="ml-auto flex items-center gap-2">
        <ThemeToggle />
        <Button as-child size="sm">
          <RouterLink to="/achievements/new"> + Log Win </RouterLink>
        </Button>
      </div>
    </div>
  </header>
</template>
