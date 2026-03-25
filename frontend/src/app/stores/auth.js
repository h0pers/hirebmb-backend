import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '@/app/lib/api'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const _fetched = ref(false)
  const isAuthenticated = computed(() => user.value !== null)

  async function fetchUser() {
    try {
      user.value = await api.get('/auth/user/')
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
    await login(email, password1)
  }

  async function logout() {
    await api.post('/auth/logout/')
    user.value = null
  }

  async function googleCallback(code) {
    await api.post('/auth/social/google/', { code })
    await fetchUser()
  }

  return { user, _fetched, isAuthenticated, fetchUser, login, signup, logout, googleCallback }
})
