<script setup>
import { ref, computed, watch } from 'vue'
import { IconLoader2, IconCheck, IconAlertCircle } from '@tabler/icons-vue'
import AppSidebar from '@/components/AppSidebar.vue'
import SiteHeader from '@/components/SiteHeader.vue'
import { SidebarInset, SidebarProvider } from '@/components/ui/sidebar'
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
    <SidebarInset>
      <SiteHeader title="Account" />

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

        <!-- ── Password ──────────────────────────────────────────────────── -->
        <section class="flex flex-col gap-6">
          <div>
            <h2 class="text-base font-semibold">Password</h2>
            <p class="text-sm text-muted-foreground">Change your account password.</p>
          </div>

          <div class="flex flex-col gap-4">
            <div class="flex flex-col gap-1.5">
              <Label for="old_password">Current password</Label>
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
    </SidebarInset>
  </SidebarProvider>
</template>
