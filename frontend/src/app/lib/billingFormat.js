export function formatAmount(amount, currency) {
  const code = (currency ?? 'USD').toUpperCase()
  const number = new Intl.NumberFormat('en-US', {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  }).format(Number(amount ?? 0))
  const symbol =
    new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: code,
      currencyDisplay: 'narrowSymbol',
    })
      .formatToParts(0)
      .find((p) => p.type === 'currency')?.value ?? code
  return `${number}${symbol}`
}

export function formatCents(cents, currency) {
  return formatAmount(Number(cents ?? 0) / 100, currency)
}

export function formatInterval(interval, intervalCount) {
  return intervalCount === 1 ? `per ${interval}` : `every ${intervalCount} ${interval}s`
}

export function formatDate(isoString) {
  if (!isoString) return '-'
  return new Date(isoString).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })
}