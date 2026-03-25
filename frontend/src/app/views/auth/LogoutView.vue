<script setup>
import { onMounted } from 'vue'
import { useAuthStore } from '@/app/stores/auth'

const auth = useAuthStore()

onMounted(async () => {
  await auth.logout()
  window.location.href = '/'
})
</script>

<template>
  <div class="min-h-screen bg-background flex items-center justify-center">
    <p class="text-sm text-muted-foreground">Signing out…</p>
  </div>
</template>
