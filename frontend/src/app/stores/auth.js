import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import posthog from 'posthog-js'
import { api } from '@/app/lib/api'
import { redirectToGoogleConnect } from '@/app/lib/google-oauth'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const _fetched = ref(false)
  const isAuthenticated = computed(() => user.value !== null)
  const isTrialEligible = computed(() => user.value?.is_trial_eligible ?? true)
  const subscriptionFeatures = computed(() => user.value?.subscription_features ?? {})
  function hasFeature(feature) {
    return subscriptionFeatures.value[feature] === true
  }
  const displayName = computed(
    () =>
      [user.value?.first_name, user.value?.last_name].filter(Boolean).join(' ') ||
      user.value?.email?.split('@')[0] ||
      'User',
  )

  const socialAccounts = ref([])

  async function fetchSocialAccounts() {
    const res = await api.get('/auth/social/accounts/')
    socialAccounts.value = res.results ?? res
  }

  async function disconnectSocialAccount(id) {
    await api.delete(`/auth/social/accounts/${id}/`)
    socialAccounts.value = socialAccounts.value.filter((a) => a.id !== id)
  }

  async function connectGoogle(code) {
    await api.post('/auth/social/google/connect/', { code })
    await fetchSocialAccounts()
  }

  function startGoogleConnect() {
    redirectToGoogleConnect()
  }

  async function fetchUser() {
    try {
      user.value = await api.get('/auth/user/')
      posthog.identify(String(user.value.pk), {
        email: user.value.email,
        name: [user.value.first_name, user.value.last_name].filter(Boolean).join(' ') || undefined,
      })
    } catch {
      user.value = null
    } finally {
      _fetched.value = true
    }
  }

  async function login(email, password) {
    await api.post('/auth/login/', { email, password })
    await fetchUser()
  }

  async function signup(email, password1, password2) {
    await api.post('/auth/registration/', { email, password1, password2 })
  }

  async function logout() {
    await api.post('/auth/logout/')
    user.value = null
    posthog.reset()
  }

  async function googleCallback(code) {
    await api.post('/auth/social/google/', { code })
    await fetchUser()
  }

  async function resendVerification(email) {
    await api.post('/auth/registration/resend-email/', { email })
  }

  async function passwordReset(email) {
    await api.post('/auth/password/reset/', { email })
  }

  async function passwordResetConfirm(uid, token, newPassword1, newPassword2) {
    await api.post('/auth/password/reset/confirm/', {
      uid,
      token,
      new_password1: newPassword1,
      new_password2: newPassword2,
    })
  }

  // ─── Email management ─────────────────────────────────────────────────────
  async function changeEmail(email) {
    const pending = await api.post('/auth/email/change/', { email })
    user.value = { ...user.value, pending_email: pending }
  }

  async function cancelEmailChange(id) {
    await api.delete(`/auth/email/${id}/cancel/`)
    await fetchUser()
  }

  async function verifyEmail(key) {
    await api.post('/auth/registration/verify-email/', { key })
    await fetchUser()
  }

  return {
    user,
    _fetched,
    isAuthenticated,
    isTrialEligible,
    subscriptionFeatures,
    hasFeature,
    displayName,
    socialAccounts,
    fetchUser,
    login,
    signup,
    logout,
    googleCallback,
    fetchSocialAccounts,
    disconnectSocialAccount,
    connectGoogle,
    startGoogleConnect,
    resendVerification,
    passwordReset,
    passwordResetConfirm,
    changeEmail,
    cancelEmailChange,
    verifyEmail,
  }
})
