import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/app/stores/auth'

const routes = [
  {
    path: '/',
    component: () => import('@/app/views/DashboardView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/login',
    component: () => import('@/app/views/auth/LoginView.vue'),
    meta: { guestOnly: true },
  },
  {
    path: '/signup',
    component: () => import('@/app/views/auth/SignupView.vue'),
    meta: { guestOnly: true },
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
    path: '/promote',
    component: () => import('@/app/views/AiView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/logout',
    component: () => import('@/app/views/auth/LogoutView.vue'),
  },
  {
    path: '/auth/callback/google',
    component: () => import('@/app/views/auth/GoogleCallbackView.vue'),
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
    return { path: '/login' }
  }

  if (to.meta.guestOnly && auth.isAuthenticated) {
    return { path: '/' }
  }
})

export default router
