import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/app/lib/api'

export const useAchievementsStore = defineStore('achievements', () => {
  const items = ref([])
  const loading = ref(false)
  const error = ref(null)

  async function fetchAll() {
    loading.value = true
    error.value = null
    try {
      // Fetch all pages
      let path = '/tracker/achievements/?page_size=100'
      const all = []
      while (path) {
        const data = await api.get(path)
        all.push(...data.results)
        if (data.next) {
          // data.next is an absolute URL like http://host/api/v1/tracker/achievements/?page=2
          const url = new URL(data.next)
          path = url.pathname.replace('/api/v1', '') + url.search
        } else {
          path = null
        }
      }
      items.value = all
    } catch (e) {
      error.value = e
    } finally {
      loading.value = false
    }
  }

  async function create(payload) {
    const created = await api.post('/tracker/achievements/', payload)
    items.value.unshift(created)
    return created
  }

  async function update(id, payload) {
    const updated = await api.patch(`/tracker/achievements/${id}/`, payload)
    const idx = items.value.findIndex((a) => a.id === id)
    if (idx !== -1) items.value[idx] = updated
    return updated
  }

  async function remove(id) {
    await api.delete(`/tracker/achievements/${id}/`)
    items.value = items.value.filter((a) => a.id !== id)
  }

  return { items, loading, error, fetchAll, create, update, remove }
})
