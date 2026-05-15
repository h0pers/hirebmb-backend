import strftime from 'strftime'

export function fmtDate(str, format = '%b %Y', fallback = 'Present') {
  if (!str) return fallback
  const [y, m, d] = str.split('-').map(Number)
  return strftime(format, new Date(y, m - 1, d))
}

export function fmtDuration(startStr, endStr) {
  if (!startStr) return ''
  const start = new Date(startStr)
  const end = endStr ? new Date(endStr) : new Date()
  const months = (end.getFullYear() - start.getFullYear()) * 12 + (end.getMonth() - start.getMonth())
  if (months < 1) return '< 1 mo'
  const yrs = Math.floor(months / 12)
  const mos = months % 12
  return [yrs && `${yrs} yr`, mos && `${mos} mo`].filter(Boolean).join(' ')
}
