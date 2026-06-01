import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/app/lib/api'
import { Metric } from '@/app/lib/quota'

export { Metric }

export const useQuotasStore = defineStore('quotas', () => {
  const serverTime = ref(null)
  const metrics = ref([])
  const loading = ref(false)
  const loaded = ref(false)

  let fetchPromise = null

  async function fetch() {
    if (fetchPromise) return fetchPromise
    loading.value = true
    fetchPromise = (async () => {
      try {
        const data = await api.get('/payments/quotas/')
        serverTime.value = data.server_time
        metrics.value = data.metrics
        loaded.value = true
      } finally {
        loading.value = false
        fetchPromise = null
      }
    })()
    return fetchPromise
  }

  function get(metric) {
    return metrics.value.find((m) => m.metric === metric) ?? null
  }

  return { serverTime, metrics, loading, loaded, fetch, get }
})