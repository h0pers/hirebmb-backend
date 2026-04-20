<script setup>
import { useRouter } from 'vue-router'
import { useForm, useField } from 'vee-validate'
import { toTypedSchema } from '@vee-validate/zod'
import { z } from 'zod'
import { ref } from 'vue'
import { useAuthStore } from '@/app/stores/auth'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Separator } from '@/components/ui/separator'
import { redirectToGoogle } from '@/app/lib/google-oauth'

const router = useRouter()
const auth = useAuthStore()

const schema = toTypedSchema(
  z
    .object({
      email: z.string().min(1, 'Email is required.').email('Enter a valid email address.'),
      password1: z.string().min(8, 'Password must be at least 8 characters.'),
      password2: z.string().min(1, 'Please confirm your password.'),
    })
    .refine((data) => data.password1 === data.password2, {
      message: 'Passwords do not match.',
      path: ['password2'],
    }),
)

const { handleSubmit } = useForm({ validationSchema: schema })
const { value: email, errorMessage: emailError } = useField('email')
const { value: password1, errorMessage: password1Error } = useField('password1')
const { value: password2, errorMessage: password2Error } = useField('password2')

const serverError = ref(null)
const loading = ref(false)

const onSubmit = handleSubmit(async (values) => {
  serverError.value = null
  loading.value = true
  try {
    await auth.signup(values.email, values.password1, values.password2)
    router.push({ path: '/signup/confirm', query: { email: values.email } })
  } catch (err) {
    serverError.value = err.data?.non_field_errors?.[0] ?? 'Registration failed. Please try again.'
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
        <a href="/" class="text-2xl font-bold tracking-tight font-display">hire<span class="text-brand">bmb</span></a>
        <p class="text-sm text-muted-foreground mt-2">Start tracking your career wins</p>
      </div>

      <!-- Card -->
      <div class="bg-card border border-border rounded-xl p-8 anim-fade-up" style="--delay: 60ms">
        <form novalidate class="space-y-5" @submit.prevent="onSubmit">
          <!-- Server error -->
          <div
            v-if="serverError"
            class="bg-destructive/10 border border-destructive/20 text-destructive text-sm rounded-md px-4 py-3"
          >
            {{ serverError }}
          </div>

          <!-- Email -->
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

          <!-- Password -->
          <div class="space-y-1.5">
            <Label for="password1">Password</Label>
            <Input
              id="password1"
              v-model="password1"
              type="password"
              placeholder="••••••••"
              autocomplete="new-password"
              :class="password1Error ? 'border-destructive' : ''"
            />
            <p v-if="password1Error" class="text-xs text-destructive">{{ password1Error }}</p>
          </div>

          <!-- Confirm password -->
          <div class="space-y-1.5">
            <Label for="password2">Confirm password</Label>
            <Input
              id="password2"
              v-model="password2"
              type="password"
              placeholder="••••••••"
              autocomplete="new-password"
              :class="password2Error ? 'border-destructive' : ''"
            />
            <p v-if="password2Error" class="text-xs text-destructive">{{ password2Error }}</p>
          </div>

          <!-- Submit + divider + Google (tight group) -->
          <div class="space-y-3">
            <Button type="submit" class="w-full" :disabled="loading">
              {{ loading ? 'Creating account…' : 'Create account' }}
            </Button>

            <div class="flex items-center gap-3">
              <Separator class="flex-1" />
              <span class="text-xs text-muted-foreground">or</span>
              <Separator class="flex-1" />
            </div>

            <Button type="button" variant="outline" class="w-full" @click="redirectToGoogle">
              <svg class="size-4" viewBox="0 0 24 24" aria-hidden="true">
                <path
                  d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
                  fill="#4285F4"
                />
                <path
                  d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                  fill="#34A853"
                />
                <path
                  d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z"
                  fill="#FBBC05"
                />
                <path
                  d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
                  fill="#EA4335"
                />
              </svg>
              Continue with Google
            </Button>
          </div>

          <p class="text-xs text-muted-foreground text-center">By signing up you agree to our terms of service.</p>
        </form>
      </div>

      <p class="text-center text-sm text-muted-foreground mt-6 anim-fade-up" style="--delay: 120ms">
        Already have an account?
        <RouterLink to="/login" class="text-foreground font-medium hover:text-brand transition-colors">
          Sign in
        </RouterLink>
      </p>
    </div>
  </div>
</template>
