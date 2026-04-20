<script setup>
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import { RouterLink } from 'vue-router'
import { useAuthStore } from '@/app/stores/auth'

const route = useRoute()
const auth = useAuthStore()

const email = route.query.email ?? ''
const resendLoading = ref(false)
const resendSent = ref(false)
const resendError = ref(null)

async function resend() {
  resendLoading.value = true
  resendSent.value = false
  resendError.value = null
  try {
    await auth.resendVerification(email)
    resendSent.value = true
  } catch {
    resendError.value = 'Failed to resend. Please try again.'
  } finally {
    resendLoading.value = false
  }
}
</script>

<template>
  <div class="min-h-screen bg-background flex items-center justify-center px-4">
    <div class="w-full max-w-sm">
      <!-- Logo -->
      <div class="text-center mb-8 anim-fade-up" style="--delay: 0ms">
        <a href="/" class="text-2xl font-bold tracking-tight font-display"> hire<span class="text-brand">bmb</span> </a>
      </div>

      <!-- Card -->
      <div class="bg-card border border-border rounded-xl p-8 space-y-5 anim-fade-up" style="--delay: 60ms">
        <!-- Icon -->
        <div class="flex justify-center">
          <div class="size-16 rounded-2xl bg-brand/10 border border-brand/20 flex items-center justify-center">
            <svg
              class="size-7 text-brand"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              stroke-width="1.5"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <rect x="2" y="4" width="20" height="16" rx="2" />
              <path d="M2 7l8.586 5.657a2 2 0 002.828 0L22 7" />
            </svg>
          </div>
        </div>

        <!-- Text -->
        <div class="text-center">
          <h1 class="font-display text-lg font-semibold tracking-tight">Check your inbox</h1>
          <p class="text-sm text-muted-foreground mt-1">We sent a verification link to</p>
          <p
            v-if="email"
            class="text-sm font-medium text-brand bg-brand/10 border border-brand/25 rounded-md px-3 py-1.5 inline-block max-w-full truncate mt-3"
          >
            {{ email }}
          </p>
          <p v-else class="text-sm text-muted-foreground mt-3">your email address</p>
        </div>

        <div class="border-t border-border"></div>

        <!-- Actions -->
        <div class="space-y-3">
          <Transition name="fade">
            <p v-if="resendSent" class="text-xs text-center text-muted-foreground">Email sent.</p>
            <p v-else-if="resendError" class="text-xs text-center text-destructive">{{ resendError }}</p>
          </Transition>

          <button
            class="w-full text-sm font-medium bg-card border border-border rounded-lg px-4 py-2.5 hover:bg-secondary/50 transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
            :disabled="resendLoading"
            @click="resend"
          >
            {{ resendLoading ? 'Sending…' : 'Resend verification email' }}
          </button>

          <RouterLink
            to="/login"
            class="block text-center text-sm text-muted-foreground hover:text-foreground transition-colors"
          >
            Back to sign in
          </RouterLink>
        </div>
      </div>

      <!-- Hint -->
      <p class="text-center text-xs text-muted-foreground mt-5 anim-fade-up" style="--delay: 120ms">
        Can't find it? Check your spam folder.
      </p>
    </div>
  </div>
</template>
