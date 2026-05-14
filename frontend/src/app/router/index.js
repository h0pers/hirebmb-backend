import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/app/stores/auth'
import { setAuthFailureHandler } from '@/app/lib/api'

const routes = [
  {
    path: '/',
    component: () => import('@/app/views/DashboardView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/account',
    component: () => import('@/app/views/AccountView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/billing',
    component: () => import('@/app/views/BillingView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/analytics',
    component: () => import('@/app/views/AnalyticsView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/reports',
    component: () => import('@/app/views/ReportsView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/promote/:chatId?',
    component: () => import('@/app/views/AiView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/',
    component: () => import('@/app/views/auth/AuthLayout.vue'),
    children: [
      {
        path: 'login',
        component: () => import('@/app/views/auth/LoginView.vue'),
        meta: { guestOnly: true },
      },
      {
        path: 'signup',
        component: () => import('@/app/views/auth/SignupView.vue'),
        meta: { guestOnly: true },
      },
      {
        path: 'signup/confirm',
        component: () => import('@/app/views/auth/SignupConfirmView.vue'),
      },
      {
        path: 'password-reset',
        component: () => import('@/app/views/auth/PasswordResetView.vue'),
      },
      {
        path: 'password-reset/confirm',
        component: () => import('@/app/views/auth/PasswordResetConfirmView.vue'),
      },
      {
        path: 'logout',
        component: () => import('@/app/views/auth/LogoutView.vue'),
      },
      {
        path: 'auth/verify-email',
        component: () => import('@/app/views/auth/VerifyEmailView.vue'),
      },
      {
        path: 'auth/callback/google',
        component: () => import('@/app/views/auth/GoogleCallbackView.vue'),
      },
    ],
  },
]

const router = createRouter({
  history: createWebHistory('/app/'),
  routes,
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()

  // Fetch user once on first navigation
  if (!auth._fetched) {
    await auth.fetchUser()
  }

  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return { path: '/login', query: { next: to.fullPath } }
  }

  if (to.meta.guestOnly && auth.isAuthenticated) {
    return { path: '/' }
  }
})

// Refresh-token failure: clear user + bounce to login (ignored if anonymous)
setAuthFailureHandler(() => {
  const auth = useAuthStore()
  if (!auth.user) return
  auth.clearUser()
  router.push({ path: '/login', query: { next: router.currentRoute.value.fullPath } })
})

export default router
