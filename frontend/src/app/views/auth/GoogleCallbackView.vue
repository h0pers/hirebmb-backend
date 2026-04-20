<script setup>
import { onMounted, ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/app/stores/auth'
import { consumeOAuthState } from '@/app/lib/google-oauth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const error = ref(null)
const intent = ref('login')

onMounted(async () => {
  const code = route.query.code
  if (!code) {
    error.value = 'No authorization code received from Google.'
    return
  }
  try {
    const state = consumeOAuthState(route.query.state)
    intent.value = state.intent
    if (state.intent === 'connect') {
      await auth.connectGoogle(code)
    } else {
      await auth.googleCallback(code)
    }
    router.push(state.next)
  } catch (err) {
    const msg =
      err.data?.non_field_errors?.[0] ??
      err.data?.detail ??
      err.data?.code?.[0] ??
      null
    error.value = msg ?? (intent.value === 'connect' ? 'Failed to connect Google account.' : 'Google sign-in failed. Please try again.')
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
      <p class="text-sm text-muted-foreground">
        {{ intent === 'connect' ? 'Connecting Google account…' : 'Signing in with Google…' }}
      </p>
    </div>

    <!-- Error -->
    <div v-else class="w-full max-w-sm text-center flex flex-col items-center gap-6">
      <div class="size-12 rounded-full bg-destructive/10 border border-destructive/20 flex items-center justify-center">
        <svg class="size-5 text-destructive" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
        </svg>
      </div>

      <div>
        <p class="text-sm font-medium text-foreground">
          {{ intent === 'connect' ? 'Could not connect account' : 'Sign-in failed' }}
        </p>
        <p class="text-sm text-muted-foreground mt-1">{{ error }}</p>
      </div>

      <div class="flex flex-col gap-2 w-full">
        <button
          v-if="intent === 'connect'"
          class="w-full text-sm font-medium bg-card border border-border rounded-lg px-4 py-2.5 hover:bg-secondary/50 transition-colors cursor-pointer"
          @click="router.push('/account')"
        >
          Back to account
        </button>
        <template v-else>
          <button
            class="w-full text-sm font-medium bg-card border border-border rounded-lg px-4 py-2.5 hover:bg-secondary/50 transition-colors cursor-pointer"
            @click="router.push('/login')"
          >
            Back to sign in
          </button>
        </template>
      </div>
    </div>
  </div>
</template>