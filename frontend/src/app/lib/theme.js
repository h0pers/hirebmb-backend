const KEY = 'theme'

export function getTheme() {
  return localStorage.getItem(KEY) || 'system'
}

export function applyTheme(theme) {
  const dark =
    theme === 'dark' ||
    (theme === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches)
  document.documentElement.classList.toggle('dark', dark)
}

export function initTheme() {
  applyTheme(getTheme())
}

export function toggleTheme() {
  const next = document.documentElement.classList.contains('dark') ? 'light' : 'dark'
  localStorage.setItem(KEY, next)
  applyTheme(next)
}
