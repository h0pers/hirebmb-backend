<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { IconLoader2, IconCheck, IconAlertCircle, IconTrash, IconPlus, IconX } from '@tabler/icons-vue'
import AppSidebar from '@/components/AppSidebar.vue'
import SiteHeader from '@/components/SiteHeader.vue'
import { SidebarInset, SidebarProvider } from '@/components/ui/sidebar'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useAuthStore } from '@/app/stores/auth'
import { api } from '@/app/lib/api'

const auth = useAuthStore()

// ─── Profile form ─────────────────────────────────────────────────────────────
const profile = ref({ first_name: '', last_name: '', email: '' })
const profileSaving = ref(false)
const profileStatus = ref(null) // 'success' | 'error'
const profileError = ref('')

watch(
  () => auth.user,
  (u) => {
    if (u) {
      profile.value = {
        first_name: u.first_name ?? '',
        last_name: u.last_name ?? '',
        email: u.email ?? '',
      }
    }
  },
  { immediate: true },
)

async function saveProfile() {
  profileSaving.value = true
  profileStatus.value = null
  try {
    const updated = await api.patch('/auth/user/', {
      first_name: profile.value.first_name,
      last_name: profile.value.last_name,
    })
    auth.user = { ...auth.user, ...updated }
    profileStatus.value = 'success'
  } catch (e) {
    profileStatus.value = 'error'
    profileError.value = e.data?.detail ?? 'Failed to save changes.'
  } finally {
    profileSaving.value = false
  }
}

// ─── Password form ────────────────────────────────────────────────────────────
const passwordForm = ref({ old_password: '', new_password1: '', new_password2: '' })
const passwordSaving = ref(false)
const passwordStatus = ref(null) // 'success' | 'error'
const passwordErrors = ref({})

async function changePassword() {
  passwordSaving.value = true
  passwordStatus.value = null
  passwordErrors.value = {}
  try {
    await api.post('/auth/password/change/', passwordForm.value)
    passwordStatus.value = 'success'
    passwordForm.value = { old_password: '', new_password1: '', new_password2: '' }
  } catch (e) {
    passwordStatus.value = 'error'
    passwordErrors.value = e.data ?? {}
  } finally {
    passwordSaving.value = false
  }
}

onMounted(async () => {
  try {
    await auth.fetchSocialAccounts()
  } finally {
    socialLoading.value = false
  }
})

// ─── Email change ─────────────────────────────────────────────────────────────
const showEmailForm = ref(false)
const newEmail = ref('')
const emailSaving = ref(false)
const emailStatus = ref(null) // 'success' | 'error'
const emailError = ref('')
const cancellingEmail = ref(false)
const resendLoading = ref(false)
const resendSent = ref(false)

watch(
  () => auth.user?.pending_email?.id,
  () => {
    resendSent.value = false
  },
)

async function resendVerification() {
  resendLoading.value = true
  try {
    await auth.resendVerification(auth.user.email)
    resendSent.value = true
  } catch {
    // silently ignore — user can retry
  } finally {
    resendLoading.value = false
  }
}

async function submitEmailChange() {
  emailSaving.value = true
  emailStatus.value = null
  try {
    await auth.changeEmail(newEmail.value)
    emailStatus.value = 'success'
    showEmailForm.value = false
    newEmail.value = ''
  } catch (e) {
    emailStatus.value = 'error'
    emailError.value = e.data?.email?.[0] ?? e.data?.detail ?? 'Failed to request email change.'
  } finally {
    emailSaving.value = false
  }
}

async function cancelEmailChange() {
  cancellingEmail.value = true
  try {
    await auth.cancelEmailChange(auth.user.pending_email.id)
    emailStatus.value = null
  } catch {
    // ignore
  } finally {
    cancellingEmail.value = false
  }
}

// ─── Social accounts ──────────────────────────────────────────────────────────
const socialLoading = ref(true)
const disconnecting = ref(null)
const disconnectError = ref('')

async function disconnect(account) {
  disconnecting.value = account.id
  disconnectError.value = ''
  try {
    await auth.disconnectSocialAccount(account.id)
  } catch {
    disconnectError.value = 'Failed to disconnect. Try again.'
  } finally {
    disconnecting.value = null
  }
}

const googleAccount = computed(() => auth.socialAccounts.find((a) => a.provider === 'google'))

// ─── Avatar initials ──────────────────────────────────────────────────────────
const initials = computed(() => {
  const u = auth.user
  if (!u) return '?'
  if (u.first_name || u.last_name) {
    return ((u.first_name?.[0] ?? '') + (u.last_name?.[0] ?? '')).toUpperCase()
  }
  return u.email?.[0]?.toUpperCase() ?? '?'
})
</script>

<template>
  <SidebarProvider>
    <AppSidebar />
    <SidebarInset class="flex flex-col h-svh overflow-hidden">
      <SiteHeader title="Account" />

      <ScrollArea class="flex-1 min-h-0">
        <div class="w-full max-w-3xl mx-auto px-6 py-8 flex flex-col gap-10">
          <!-- ── Profile ───────────────────────────────────────────────────── -->
          <section class="flex flex-col gap-6">
            <div>
              <h2 class="text-base font-semibold">Profile</h2>
              <p class="text-sm text-muted-foreground">Update your name displayed in the app.</p>
            </div>

            <!-- Avatar -->
            <div class="flex items-center gap-4">
              <div
                class="size-14 rounded-full bg-primary text-primary-foreground flex items-center justify-center text-lg font-semibold shrink-0"
              >
                {{ initials }}
              </div>
              <div>
                <p class="text-sm font-medium">{{ auth.user?.email }}</p>
                <p class="text-xs text-muted-foreground">Email cannot be changed here.</p>
              </div>
            </div>

            <div class="grid grid-cols-2 gap-4">
              <div class="flex flex-col gap-1.5">
                <Label for="first_name">First name</Label>
                <Input id="first_name" v-model="profile.first_name" placeholder="Jane" />
              </div>
              <div class="flex flex-col gap-1.5">
                <Label for="last_name">Last name</Label>
                <Input id="last_name" v-model="profile.last_name" placeholder="Smith" />
              </div>
            </div>

            <div v-if="profileStatus === 'success'" class="flex items-center gap-2 text-sm text-emerald-400">
              <IconCheck class="size-4" />
              Profile saved.
            </div>
            <div v-else-if="profileStatus === 'error'" class="flex items-center gap-2 text-sm text-destructive">
              <IconAlertCircle class="size-4" />
              {{ profileError }}
            </div>

            <div>
              <Button :disabled="profileSaving" @click="saveProfile">
                <IconLoader2 v-if="profileSaving" class="size-4 animate-spin" />
                Save changes
              </Button>
            </div>
          </section>

          <div class="border-t border-border" />

          <!-- ── Email ────────────────────────────────────────────────────── -->
          <section class="flex flex-col gap-6">
            <div>
              <h2 class="text-base font-semibold">Email address</h2>
              <p class="text-sm text-muted-foreground">Change the email associated with your account.</p>
            </div>

            <div class="rounded-lg border border-border overflow-hidden divide-y divide-border">
              <!-- Current email row -->
              <div class="flex items-center gap-3 px-4 py-3.5 bg-card/40">
                <div
                  class="size-2 rounded-full shrink-0 mt-px"
                  :class="auth.user?.pending_email?.primary ? 'bg-amber-400' : 'bg-emerald-400'"
                />
                <div class="flex-1 min-w-0">
                  <p class="text-sm font-medium truncate">{{ auth.user?.email }}</p>
                  <p v-if="!auth.user?.pending_email" class="text-xs mt-0.5 text-emerald-500">Verified</p>
                  <p v-else-if="auth.user.pending_email.primary" class="text-xs mt-0.5 text-amber-500">
                    Not verified · check your inbox
                  </p>
                </div>
                <div class="flex items-center gap-3 shrink-0">
                  <button
                    v-if="auth.user?.pending_email?.primary"
                    class="text-xs font-medium text-amber-500 hover:text-amber-400 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
                    :disabled="resendLoading || resendSent"
                    @click="resendVerification"
                  >
                    {{ resendSent ? 'Sent' : resendLoading ? 'Sending…' : 'Resend' }}
                  </button>
                  <Button
                    v-if="!showEmailForm && (!auth.user?.pending_email || auth.user.pending_email.primary)"
                    variant="outline"
                    size="sm"
                    @click="showEmailForm = true"
                  >
                    Change
                  </Button>
                </div>
              </div>

              <!-- Pending change row -->
              <div
                v-if="auth.user?.pending_email && !auth.user.pending_email.primary"
                class="flex items-center gap-3 px-4 py-3.5 bg-card/20"
              >
                <div class="size-2 rounded-full shrink-0 mt-px bg-muted-foreground/30 ring-1 ring-border" />
                <div class="flex-1 min-w-0">
                  <p class="text-sm font-medium truncate">{{ auth.user.pending_email.email }}</p>
                  <p class="text-xs text-muted-foreground mt-0.5">Pending · check your inbox to verify</p>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  class="gap-1.5 shrink-0 text-muted-foreground hover:text-foreground"
                  :disabled="cancellingEmail"
                  @click="cancelEmailChange"
                >
                  <IconLoader2 v-if="cancellingEmail" class="size-3.5 animate-spin" />
                  <IconX v-else class="size-3.5" />
                  Cancel
                </Button>
              </div>

              <!-- Inline change form -->
              <div v-if="showEmailForm" class="px-4 py-4 bg-card/20 flex flex-col gap-6">
                <div class="flex flex-col gap-1.5">
                  <Label for="new_email" class="text-xs text-muted-foreground">New email address</Label>
                  <Input
                    id="new_email"
                    v-model="newEmail"
                    type="email"
                    placeholder="new@example.com"
                    autocomplete="email"
                  />
                </div>
                <div v-if="emailStatus === 'error'" class="flex items-center gap-1.5 text-xs text-destructive">
                  <IconAlertCircle class="size-3.5 shrink-0" />
                  {{ emailError }}
                </div>
                <div class="flex gap-2">
                  <Button size="sm" :disabled="emailSaving || !newEmail" @click="submitEmailChange">
                    <IconLoader2 v-if="emailSaving" class="size-4 animate-spin" />
                    Send verification
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    :disabled="emailSaving"
                    @click="
                      showEmailForm = false
                      emailStatus = null
                    "
                  >
                    Cancel
                  </Button>
                </div>
              </div>
            </div>

            <!-- Success feedback -->
            <div v-if="emailStatus === 'success'" class="flex items-center gap-2 text-sm text-emerald-400">
              <IconCheck class="size-4" />
              Verification email sent. Check your inbox to confirm the change.
            </div>
          </section>

          <div class="border-t border-border" />

          <!-- ── Password ──────────────────────────────────────────────────── -->
          <section class="flex flex-col gap-6">
            <div>
              <h2 class="text-base font-semibold">Password</h2>
              <p class="text-sm text-muted-foreground">Change your account password.</p>
            </div>

            <div class="flex flex-col gap-4">
              <div class="flex flex-col gap-1.5">
                <div class="flex items-center justify-between">
                  <Label for="old_password">Current password</Label>
                  <RouterLink
                    to="/password-reset"
                    class="text-xs text-muted-foreground hover:text-foreground transition-colors"
                  >
                    Forgot password?
                  </RouterLink>
                </div>
                <Input
                  id="old_password"
                  v-model="passwordForm.old_password"
                  type="password"
                  autocomplete="current-password"
                  :class="passwordErrors.old_password ? 'border-destructive' : ''"
                />
                <p v-if="passwordErrors.old_password" class="text-xs text-destructive">
                  {{
                    Array.isArray(passwordErrors.old_password)
                      ? passwordErrors.old_password[0]
                      : passwordErrors.old_password
                  }}
                </p>
              </div>

              <div class="flex flex-col gap-1.5">
                <Label for="new_password1">New password</Label>
                <Input
                  id="new_password1"
                  v-model="passwordForm.new_password1"
                  type="password"
                  autocomplete="new-password"
                  :class="passwordErrors.new_password1 ? 'border-destructive' : ''"
                />
                <p v-if="passwordErrors.new_password1" class="text-xs text-destructive">
                  {{
                    Array.isArray(passwordErrors.new_password1)
                      ? passwordErrors.new_password1[0]
                      : passwordErrors.new_password1
                  }}
                </p>
              </div>

              <div class="flex flex-col gap-1.5">
                <Label for="new_password2">Confirm new password</Label>
                <Input
                  id="new_password2"
                  v-model="passwordForm.new_password2"
                  type="password"
                  autocomplete="new-password"
                  :class="passwordErrors.new_password2 ? 'border-destructive' : ''"
                />
                <p v-if="passwordErrors.new_password2" class="text-xs text-destructive">
                  {{
                    Array.isArray(passwordErrors.new_password2)
                      ? passwordErrors.new_password2[0]
                      : passwordErrors.new_password2
                  }}
                </p>
              </div>
            </div>

            <div v-if="passwordStatus === 'success'" class="flex items-center gap-2 text-sm text-emerald-400">
              <IconCheck class="size-4" />
              Password changed successfully.
            </div>
            <div
              v-else-if="passwordStatus === 'error' && passwordErrors.non_field_errors"
              class="flex items-center gap-2 text-sm text-destructive"
            >
              <IconAlertCircle class="size-4" />
              {{ passwordErrors.non_field_errors[0] }}
            </div>

            <div>
              <Button :disabled="passwordSaving" @click="changePassword">
                <IconLoader2 v-if="passwordSaving" class="size-4 animate-spin" />
                Change password
              </Button>
            </div>
          </section>

          <div class="border-t border-border" />

          <!-- ── Connected accounts ───────────────────────────────────────── -->
          <section class="flex flex-col gap-6">
            <div>
              <h2 class="text-base font-semibold">Connected accounts</h2>
              <p class="text-sm text-muted-foreground">Manage third-party accounts linked for sign-in.</p>
            </div>

            <div class="flex flex-col gap-3">
              <!-- Google -->
              <div
                v-if="socialLoading"
                class="flex items-center justify-between gap-4 rounded-lg border border-border bg-card/40 px-4 py-3"
              >
                <div class="flex items-center gap-3">
                  <div class="size-5 rounded-full bg-muted animate-pulse shrink-0" />
                  <div class="flex flex-col gap-1.5">
                    <div class="h-3 w-16 rounded bg-muted animate-pulse" />
                    <div class="h-2.5 w-24 rounded bg-muted animate-pulse" />
                  </div>
                </div>
                <div class="h-7 w-20 rounded bg-muted animate-pulse shrink-0" />
              </div>
              <div
                v-else
                class="flex items-center justify-between gap-4 rounded-lg border border-border bg-card/40 px-4 py-3"
              >
                <div class="flex items-center gap-3">
                  <!-- Google icon -->
                  <svg class="size-5 shrink-0" viewBox="0 0 24 24" aria-hidden="true">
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
                  <div>
                    <p class="text-sm font-medium">Google</p>
                    <p class="text-xs text-muted-foreground">
                      {{ googleAccount ? 'Connected' : 'Not connected' }}
                    </p>
                  </div>
                </div>

                <Button
                  v-if="googleAccount"
                  variant="ghost"
                  size="sm"
                  class="text-destructive hover:text-destructive hover:bg-destructive/10 gap-1.5 shrink-0"
                  :disabled="disconnecting === googleAccount.id"
                  @click="disconnect(googleAccount)"
                >
                  <IconLoader2 v-if="disconnecting === googleAccount.id" class="size-4 animate-spin" />
                  <IconTrash v-else class="size-4" />
                  Disconnect
                </Button>
                <Button v-else variant="outline" size="sm" class="gap-1.5 shrink-0" @click="auth.startGoogleConnect()">
                  <IconPlus class="size-4" />
                  Connect
                </Button>
              </div>

              <p v-if="disconnectError" class="flex items-center gap-2 text-xs text-destructive">
                <IconAlertCircle class="size-4 shrink-0" />
                {{ disconnectError }}
              </p>
            </div>
          </section>

          <div class="border-t border-border" />

          <!-- ── Session ───────────────────────────────────────────────────── -->
          <section class="flex flex-col gap-4">
            <div>
              <h2 class="text-base font-semibold">Session</h2>
              <p class="text-sm text-muted-foreground">Sign out of your account on this device.</p>
            </div>
            <div>
              <Button variant="outline" @click="auth.logout().then(() => $router.push('/login'))"> Sign out </Button>
            </div>
          </section>
        </div>
      </ScrollArea>
    </SidebarInset>
  </SidebarProvider>
</template>
