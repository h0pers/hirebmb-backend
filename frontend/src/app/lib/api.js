const BASE_URL = '/api/v1'

async function request(path, options = {}) {
  const response = await fetch(`${BASE_URL}${path}`, {
    credentials: 'same-origin',
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  })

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
  sse: (path) => new EventSource(`${BASE_URL}${path}`),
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
