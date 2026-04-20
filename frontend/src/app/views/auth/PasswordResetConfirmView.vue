<script setup>
import { useRouter, useRoute } from 'vue-router'
import { useForm, useField } from 'vee-validate'
import { toTypedSchema } from '@vee-validate/zod'
import { z } from 'zod'
import { ref, computed } from 'vue'
import { useAuthStore } from '@/app/stores/auth'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const uid = computed(() => route.query.uid ?? '')
const token = computed(() => route.query.token ?? '')

const invalidLink = computed(() => !uid.value || !token.value)

const schema = toTypedSchema(
  z
    .object({
      new_password1: z.string().min(8, 'Password must be at least 8 characters.'),
      new_password2: z.string().min(1, 'Please confirm your password.'),
    })
    .refine((d) => d.new_password1 === d.new_password2, {
      message: 'Passwords do not match.',
      path: ['new_password2'],
    }),
)

const { handleSubmit } = useForm({ validationSchema: schema })
const { value: new_password1, errorMessage: pw1Error } = useField('new_password1')
const { value: new_password2, errorMessage: pw2Error } = useField('new_password2')

const serverError = ref(null)
const loading = ref(false)
const done = ref(false)

const onSubmit = handleSubmit(async (values) => {
  serverError.value = null
  loading.value = true
  try {
    await auth.passwordResetConfirm(uid.value, token.value, values.new_password1, values.new_password2)
    done.value = true
    setTimeout(() => router.push('/login'), 3000)
  } catch (err) {
    serverError.value =
      err.data?.token?.[0] ??
      err.data?.uid?.[0] ??
      err.data?.new_password2?.[0] ??
      err.data?.new_password1?.[0] ??
      err.data?.detail ??
      'Something went wrong. Please try again.'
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
        <p class="text-sm text-muted-foreground mt-2">Set a new password</p>
      </div>

      <!-- Card -->
      <div class="bg-card border border-border rounded-xl p-8 anim-fade-up" style="--delay: 60ms">
        <!-- Invalid link -->
        <div v-if="invalidLink" class="space-y-6">
          <div class="flex justify-center pt-2">
            <div class="relative">
              <div
                class="relative size-16 rounded-2xl bg-destructive/10 border border-destructive/20 flex items-center justify-center"
              >
                <svg
                  class="size-7 text-destructive"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  stroke-width="1.5"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <path
                    d="M12 9v4m0 4h.01M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"
                  />
                </svg>
              </div>
            </div>
          </div>

          <div class="text-center space-y-1.5">
            <h2 class="font-display text-lg font-semibold tracking-tight">Link expired</h2>
            <p class="text-sm text-muted-foreground">This reset link is invalid or has expired.</p>
          </div>

          <div class="border-t border-border"></div>

          <RouterLink
            to="/password-reset"
            class="block w-full text-center text-sm font-medium bg-card border border-border rounded-lg px-4 py-2.5 hover:bg-secondary/50 transition-colors"
          >
            Request a new link
          </RouterLink>
        </div>

        <!-- Success state -->
        <div v-else-if="done" class="space-y-6">
          <div class="flex justify-center pt-2">
            <div class="relative">
              <div
                class="relative size-16 rounded-2xl bg-brand/10 border border-brand/20 flex items-center justify-center check-pop"
              >
                <svg
                  class="size-7 text-brand"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <path d="M5 13l4 4L19 7" />
                </svg>
              </div>
            </div>
          </div>

          <div class="text-center space-y-1.5">
            <h2 class="font-display text-lg font-semibold tracking-tight">Password updated</h2>
            <p class="text-sm text-muted-foreground">Redirecting you to sign in…</p>
          </div>
        </div>

        <!-- Form -->
        <form v-else novalidate class="space-y-5" @submit.prevent="onSubmit">
          <div
            v-if="serverError"
            class="bg-destructive/10 border border-destructive/20 text-destructive text-sm rounded-md px-4 py-3"
          >
            {{ serverError }}
          </div>

          <div class="space-y-1.5">
            <Label for="new_password1">New password</Label>
            <Input
              id="new_password1"
              v-model="new_password1"
              type="password"
              placeholder="••••••••"
              autocomplete="new-password"
              :class="pw1Error ? 'border-destructive' : ''"
            />
            <p v-if="pw1Error" class="text-xs text-destructive">{{ pw1Error }}</p>
          </div>

          <div class="space-y-1.5">
            <Label for="new_password2">Confirm new password</Label>
            <Input
              id="new_password2"
              v-model="new_password2"
              type="password"
              placeholder="••••••••"
              autocomplete="new-password"
              :class="pw2Error ? 'border-destructive' : ''"
            />
            <p v-if="pw2Error" class="text-xs text-destructive">{{ pw2Error }}</p>
          </div>

          <Button type="submit" class="w-full" :disabled="loading">
            {{ loading ? 'Saving…' : 'Set new password' }}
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
