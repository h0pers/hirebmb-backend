import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api, SSE } from '@/app/lib/api'

export const useReportsStore = defineStore('reports', () => {
  const reports = ref([])
  const loading = ref(false)
  const error = ref(null)

  const _sources = new Map()

  function _upsert(report) {
    const idx = reports.value.findIndex((r) => r.id === report.id)
    if (idx !== -1) reports.value[idx] = { ...reports.value[idx], ...report }
    else reports.value.unshift(report)
  }

  function _closeSource(id) {
    _sources.get(id)?.close()
    _sources.delete(id)
  }

  function _watchReport(id) {
    if (_sources.has(id)) return

    const es = api.sse(`/tracker/reports/${id}/stream/`)
    _sources.set(id, es)

    es.addEventListener(SSE.META, async () => {
      try {
        const updated = await api.get(`/tracker/reports/${id}/`)
        _upsert(updated)
      } catch {
        // report may have been deleted while we were waiting
      }
      _closeSource(id)
    })

    const onError = () => _closeSource(id)
    es.addEventListener(SSE.ERROR, onError)
    es.onerror = onError
  }

  async function fetchAll() {
    loading.value = true
    error.value = null
    try {
      const data = await api.get('/tracker/reports/')
      reports.value = Array.isArray(data) ? data : (data.results ?? [])
      reports.value.filter((r) => r.status === 'generating').forEach((r) => _watchReport(r.id))
    } catch (e) {
      error.value = e
    } finally {
      loading.value = false
    }
  }

  async function create(payload) {
    const created = await api.post('/tracker/reports/', payload)
    reports.value.unshift(created)
    if (created.status === 'generating') _watchReport(created.id)
    return created
  }

  async function fetchOne(id) {
    const data = await api.get(`/tracker/reports/${id}/`)
    _upsert(data)
    return data
  }

  async function remove(id) {
    _closeSource(id)
    await api.delete(`/tracker/reports/${id}/`)
    reports.value = reports.value.filter((r) => r.id !== id)
  }

  async function update(id, payload) {
    const updated = await api.patch(`/tracker/reports/${id}/`, payload)
    _upsert({ id, ...updated })
    return updated
  }

  async function regenerate(id) {
    const updated = await api.post(`/tracker/reports/${id}/regenerate/`)
    _upsert(updated)
    _watchReport(id)
  }

  function stopAll() {
    _sources.forEach((_, id) => _closeSource(id))
  }

  return { reports, loading, error, fetchAll, fetchOne, create, update, remove, regenerate, stopAll }
})
