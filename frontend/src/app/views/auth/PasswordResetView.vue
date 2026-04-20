<script setup>
import { useForm, useField } from 'vee-validate'
import { toTypedSchema } from '@vee-validate/zod'
import { z } from 'zod'
import { ref } from 'vue'
import { useAuthStore } from '@/app/stores/auth'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

const auth = useAuthStore()

const schema = toTypedSchema(
  z.object({
    email: z.string().min(1, 'Email is required.').email('Enter a valid email address.'),
  }),
)

const { handleSubmit } = useForm({ validationSchema: schema })
const { value: email, errorMessage: emailError } = useField('email')

const serverError = ref(null)
const loading = ref(false)
const sent = ref(false)

const onSubmit = handleSubmit(async (values) => {
  serverError.value = null
  loading.value = true
  try {
    await auth.passwordReset(values.email)
    sent.value = true
  } catch (err) {
    serverError.value = err.data?.email?.[0] ?? err.data?.detail ?? 'Something went wrong. Please try again.'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="min-h-screen bg-background flex items-center justify-center px-4">
    <div class="w-full max-w-sm">
      <!-- Logo -->
      <div class="text-center mb-8 anim-fade-up" style="--delay: 0ms">
        <a href="/" class="text-2xl font-bold tracking-tight font-display"> hire<span class="text-brand">bmb</span> </a>
        <p class="text-sm text-muted-foreground mt-2">Reset your password</p>
      </div>

      <!-- Card -->
      <div class="bg-card border border-border rounded-xl p-8 anim-fade-up" style="--delay: 60ms">
        <!-- Sent state -->
        <div v-if="sent" class="space-y-5">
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
                <path d="M2 7l8.586 5.657a2 2 0 002.828 0L21 7" />
              </svg>
            </div>
          </div>

          <div class="text-center">
            <h2 class="font-display text-lg font-semibold tracking-tight">Check your inbox</h2>
            <p class="text-sm text-muted-foreground mt-1">We sent a reset link to</p>
            <p
              class="text-sm font-medium text-brand bg-brand/10 border border-brand/25 rounded-md px-3 py-1.5 inline-block max-w-full truncate mt-3"
            >
              {{ email }}
            </p>
            <p class="text-xs text-muted-foreground mt-2">The link expires in 15 minutes.</p>
          </div>

          <div class="border-t border-border"></div>

          <button
            class="w-full text-sm font-medium bg-card border border-border rounded-lg px-4 py-2.5 hover:bg-secondary/50 transition-colors cursor-pointer"
            @click="sent = false"
          >
            Try a different email
          </button>
        </div>

        <!-- Form -->
        <form v-else novalidate class="space-y-5" @submit.prevent="onSubmit">
          <p class="text-sm text-muted-foreground">
            Enter your email and we'll send you a link to reset your password.
          </p>

          <div
            v-if="serverError"
            class="bg-destructive/10 border border-destructive/20 text-destructive text-sm rounded-md px-4 py-3"
          >
            {{ serverError }}
          </div>

          <div class="space-y-1.5">
            <Label for="email">Email</Label>
            <Input
              id="email"
              v-model="email"
              type="email"
              placeholder="you@example.com"
              autocomplete="email"
              :class="emailError ? 'border-destructive' : ''"
            />
            <p v-if="emailError" class="text-xs text-destructive">{{ emailError }}</p>
          </div>

          <Button type="submit" class="w-full" :disabled="loading">
            {{ loading ? 'Sending…' : 'Send reset link' }}
          </Button>
        </form>
      </div>

      <p class="text-center text-sm text-muted-foreground mt-6 anim-fade-up" style="--delay: 120ms">
        <RouterLink to="/login" class="text-foreground font-medium hover:text-brand transition-colors">
          Back to sign in
        </RouterLink>
      </p>
    </div>
  </div>
</template>
