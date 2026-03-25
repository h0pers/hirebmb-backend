const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

export function fmtDate(str) {
  if (!str) return 'Present'
  const [y, m] = str.split('-').map(Number)
  return `${MONTHS[m - 1]} ${y}`
}

export function fmtDuration(startStr, endStr) {
  const start = new Date(startStr)
  const end = endStr ? new Date(endStr) : new Date()
  const months = (end.getFullYear() - start.getFullYear()) * 12 + (end.getMonth() - start.getMonth())
  if (months < 1) return '< 1 mo'
  const yrs = Math.floor(months / 12)
  const mos = months % 12
  return [yrs && `${yrs} yr`, mos && `${mos} mo`].filter(Boolean).join(' ')
}
