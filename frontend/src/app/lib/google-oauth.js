import router from '@/app/router'

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID
const SESSION_KEY = 'oauth_state'

function buildGoogleRedirect({ next = '/', intent = 'login' } = {}) {
  const nonce = crypto.randomUUID()
  sessionStorage.setItem(SESSION_KEY, JSON.stringify({ nonce, next, intent }))

  const redirectUri = new URL(router.resolve({ path: '/auth/callback/google' }).href, window.location.origin).href

  const params = new URLSearchParams({
    client_id: GOOGLE_CLIENT_ID,
    redirect_uri: redirectUri,
    response_type: 'code',
    scope: 'openid email profile',
    access_type: 'online',
    state: nonce,
  })

  window.location.href = `https://accounts.google.com/o/oauth2/v2/auth?${params}`
}

export function redirectToGoogle(next = '/') {
  buildGoogleRedirect({ next, intent: 'login' })
}

export function redirectToGoogleConnect() {
  buildGoogleRedirect({ next: '/account', intent: 'connect' })
}

export function consumeOAuthState(returnedState) {
  const raw = sessionStorage.getItem(SESSION_KEY)
  sessionStorage.removeItem(SESSION_KEY)
  if (!raw) return { next: '/', intent: 'login' }

  try {
    const { nonce, next, intent } = JSON.parse(raw)
    if (returnedState !== nonce) return { next: '/', intent: 'login' }
    if (!next || !next.startsWith('/') || next.startsWith('//')) return { next: '/', intent: 'login' }
    return { next, intent: intent ?? 'login' }
  } catch {
    return { next: '/', intent: 'login' }
  }
}
