const BASE_URL = '/api/v1'
const REFRESH_PATH = '/auth/token/refresh/'
const LOGIN_PATH = '/auth/login/'
const REFRESH_BUFFER_MS = 60_000

let refreshPromise = null
let refreshTimer = null
let authFailureHandler = null

export function setAuthFailureHandler(fn) {
  authFailureHandler = fn
}

export function cancelScheduledRefresh() {
  if (refreshTimer) {
    clearTimeout(refreshTimer)
    refreshTimer = null
  }
}

// Schedule silent refresh ~60s before access token expiry (or 80% of TTL for short tokens)
export function scheduleRefresh(accessExpirationISO) {
  cancelScheduledRefresh()
  if (!accessExpirationISO) return
  const ttl = new Date(accessExpirationISO).getTime() - Date.now()
  const buffer = Math.min(REFRESH_BUFFER_MS, Math.max(ttl * 0.2, 1000))
  const delay = Math.max(ttl - buffer, 0)
  refreshTimer = setTimeout(() => {
    refreshAccessToken().catch(() => authFailureHandler?.())
  }, delay)
}

export function refreshAccessToken() {
  if (refreshPromise) return refreshPromise
  refreshPromise = fetch(`${BASE_URL}${REFRESH_PATH}`, {
    method: 'POST',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
  })
    .then(async (res) => {
      if (!res.ok) throw new Error('refresh failed')
      const data = await res.json()
      scheduleRefresh(data.access_expiration)
      return data
    })
    .catch((e) => {
      cancelScheduledRefresh()
      throw e
    })
    .finally(() => {
      refreshPromise = null
    })
  return refreshPromise
}

function doFetch(path, options) {
  const isFormData = options.body instanceof FormData
  return fetch(`${BASE_URL}${path}`, {
    credentials: 'same-origin',
    headers: {
      ...(!isFormData && { 'Content-Type': 'application/json' }),
      ...options.headers,
    },
    ...options,
  })
}

async function request(path, options = {}) {
  let response = await doFetch(path, options)

  if (response.status === 401 && path !== REFRESH_PATH && path !== LOGIN_PATH) {
    try {
      await refreshAccessToken()
      response = await doFetch(path, options)
    } catch {
      authFailureHandler?.()
    }
  }

  if (options?.rawResponse) return response

  if (response.status === 204) return null

  const data = await response.json()

  if (!response.ok) {
    const error = new Error('API error')
    error.status = response.status
    error.data = data
    throw error
  }

  return data
}

export const api = {
  get: (path) => request(path),
  post: (path, body) => request(path, { method: 'POST', body: JSON.stringify(body) }),
  put: (path, body) => request(path, { method: 'PUT', body: JSON.stringify(body) }),
  patch: (path, body) => request(path, { method: 'PATCH', body: JSON.stringify(body) }),
  delete: (path) => request(path, { method: 'DELETE' }),
  postForm: (path, formData, signal = null) =>
    request(path, { method: 'POST', body: formData, ...(signal !== null && { signal }) }),
  sse: (path) => new EventSource(`${BASE_URL}${path}`),
  postStream: (path, body = null, signal = null) =>
    request(path, {
      method: 'POST',
      ...(body !== null && { body: JSON.stringify(body) }),
      ...(signal !== null && { signal }),
      rawResponse: true,
    }),
}

export function isForbidden(e) {
  return e?.status === 403
}

export const SSE = {
  META: 'meta',
  CHUNK: 'chunk',
  ERROR: 'error',
  DONE: 'done',
}
