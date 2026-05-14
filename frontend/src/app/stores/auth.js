import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import posthog from 'posthog-js'
import { api, scheduleRefresh, cancelScheduledRefresh, refreshAccessToken } from '@/app/lib/api'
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

  function identifyUser(u) {
    user.value = u
    posthog.identify(String(u.pk), {
      email: u.email,
      name: [u.first_name, u.last_name].filter(Boolean).join(' ') || undefined,
    })
    _fetched.value = true
  }

  let fetchUserPromise = null
  async function fetchUser() {
    if (fetchUserPromise) return fetchUserPromise
    fetchUserPromise = (async () => {
      try {
        identifyUser(await api.get('/auth/user/'))
        // Populate silent refresh timer post-reload (access_expiration not in /auth/user/ response)
        refreshAccessToken().catch(() => {})
      } catch (e) {
        // Only auth failures clear the user; transient errors (5xx/network) keep state
        if (e?.status === 401) user.value = null
        _fetched.value = true
      } finally {
        fetchUserPromise = null
      }
    })()
    return fetchUserPromise
  }

  async function login(email, password) {
    const res = await api.post('/auth/login/', { email, password })
    identifyUser(res.user)
    scheduleRefresh(res.access_expiration)
  }

  async function signup(email, password1, password2) {
    await api.post('/auth/registration/', { email, password1, password2 })
  }

  function clearUser() {
    user.value = null
    posthog.reset()
    cancelScheduledRefresh()
  }

  async function logout() {
    cancelScheduledRefresh()
    await api.post('/auth/logout/')
    clearUser()
  }

  async function googleCallback(code) {
    const res = await api.post('/auth/social/google/', { code })
    identifyUser(res.user)
    scheduleRefresh(res.access_expiration)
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
    clearUser,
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
