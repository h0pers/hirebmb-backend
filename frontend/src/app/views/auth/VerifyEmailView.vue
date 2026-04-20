<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/app/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const error = ref(null)

onMounted(async () => {
  const key = route.query.key
  if (!key) {
    error.value = 'No verification key found in the link.'
    return
  }
  try {
    await auth.verifyEmail(key)
    router.push('/account')
  } catch (err) {
    error.value =
      err.data?.key?.[0] ??
      err.data?.detail ??
      'Verification failed. The link may have expired.'
  }
})
</script>

<template>
  <div class="min-h-screen bg-background flex items-center justify-center px-4">
    <!-- Loading -->
    <div v-if="!error" class="flex flex-col items-center gap-3 text-center">
      <svg class="size-5 animate-spin text-muted-foreground" fill="none" viewBox="0 0 24 24">
        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
      </svg>
      <p class="text-sm text-muted-foreground">Verifying your email…</p>
    </div>

    <!-- Error -->
    <div v-else class="w-full max-w-sm text-center flex flex-col items-center gap-6">
      <div class="size-12 rounded-full bg-destructive/10 border border-destructive/20 flex items-center justify-center">
        <svg class="size-5 text-destructive" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
        </svg>
      </div>
      <div>
        <p class="text-sm font-medium">Verification failed</p>
        <p class="text-sm text-muted-foreground mt-1">{{ error }}</p>
      </div>
      <button
        class="w-full text-sm font-medium bg-card border border-border rounded-lg px-4 py-2.5 hover:bg-secondary/50 transition-colors cursor-pointer"
        @click="router.push('/account')"
      >
        Back to account
      </button>
    </div>
  </div>
</template>