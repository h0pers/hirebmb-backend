import { computed } from 'vue'
import { useQuotasStore } from '@/app/stores/quotas'
import { METRIC_META, severity } from '@/app/lib/quota'

const SEVERITY_ORDER = { unlimited: -1, ok: 0, warning: 1, critical: 2, exhausted: 3, blocked: 4 }

export function useBillingQuotas() {
  const quotas = useQuotasStore()

  const orderedQuotas = computed(() =>
    [...quotas.metrics].sort((a, b) => SEVERITY_ORDER[severity(b)] - SEVERITY_ORDER[severity(a)]),
  )

  const attentionQuotas = computed(() =>
    quotas.metrics.filter((q) => {
      const s = severity(q)
      return s === 'critical' || s === 'exhausted'
    }),
  )

  const attentionSummary = computed(() => {
    const list = attentionQuotas.value
    if (!list.length) return null
    if (list.length === 1) {
      const q = list[0]
      const label = METRIC_META[q.metric]?.label ?? q.metric_label
      return q.is_exhausted ? `${label} limit reached` : `${label} almost out`
    }
    return `${list.length} quotas need attention`
  })

  const quotasLoading = computed(() => quotas.loading)

  return {
    orderedQuotas,
    attentionQuotas,
    attentionSummary,
    quotasLoading,
    fetchQuotas: quotas.fetch,
  }
}
