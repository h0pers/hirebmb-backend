import posthog from 'posthog-js'

export function initPostHog() {
  if (!import.meta.env.VITE_POSTHOG_API_KEY) return
  posthog.init(import.meta.env.VITE_POSTHOG_API_KEY, {
    api_host: import.meta.env.VITE_POSTHOG_HOST || 'https://eu.i.posthog.com',
    defaults: '2026-01-30',
  })
}