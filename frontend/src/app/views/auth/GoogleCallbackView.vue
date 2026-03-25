<script setup>
import { onMounted, ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/app/stores/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const error = ref(null)

onMounted(async () => {
  const code = route.query.code
  if (!code) {
    error.value = 'No authorization code received.'
    return
  }
  try {
    await auth.googleCallback(code)
    router.push('/')
  } catch {
    error.value = 'Google sign-in failed. Please try again.'
  }
})
</script>

<template>
  <div class="min-h-screen bg-background flex items-center justify-center">
    <div v-if="error" class="text-sm text-destructive">{{ error }}</div>
    <p v-else class="text-sm text-muted-foreground">Signing in with Google…</p>
  </div>
</template>
