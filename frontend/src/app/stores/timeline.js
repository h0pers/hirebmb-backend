import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/app/lib/api'

export const useTimelineStore = defineStore('timeline', () => {
  const events = ref([])
  const loading = ref(false)
  const error = ref(null)

  async function fetchAll() {
    loading.value = true
    error.value = null
    try {
      let path = '/tracker/career-events/?page_size=100'
      const all = []
      while (path) {
        const data = await api.get(path)
        all.push(...data.results)
        if (data.next) {
          const url = new URL(data.next)
          path = url.pathname.replace('/api/v1', '') + url.search
        } else {
          path = null
        }
      }
      events.value = all
    } catch (e) {
      error.value = e
    } finally {
      loading.value = false
    }
  }

  async function create(payload) {
    const created = await api.post('/tracker/career-events/', payload)
    events.value.unshift(created)
    events.value.sort((a, b) => new Date(b.start_date) - new Date(a.start_date))
    return created
  }

  async function update(id, payload) {
    const updated = await api.patch(`/tracker/career-events/${id}/`, payload)
    const idx = events.value.findIndex((e) => e.id === id)
    if (idx !== -1) events.value[idx] = updated
    events.value.sort((a, b) => new Date(b.start_date) - new Date(a.start_date))
    return updated
  }

  async function remove(id) {
    await api.delete(`/tracker/career-events/${id}/`)
    events.value = events.value.filter((e) => e.id !== id)
  }

  return { events, loading, error, fetchAll, create, update, remove }
})
