<script setup>
import { ref } from 'vue'
import { IconSun, IconMoon } from '@tabler/icons-vue'
import { toggleTheme } from '@/app/lib/theme.js'

const isDark = ref(document.documentElement.classList.contains('dark'))

function toggle() {
  toggleTheme()
  isDark.value = document.documentElement.classList.contains('dark')
}
</script>

<template>
  <button
    type="button"
    :aria-label="isDark ? 'Switch to light mode' : 'Switch to dark mode'"
    class="inline-flex items-center justify-center rounded-md size-8 text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
    @click="toggle"
  >
    <IconSun v-if="!isDark" class="size-4" />
    <IconMoon v-else class="size-4" />
  </button>
</template>
