import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/app/lib/api'

const SECTION_PAGE_SIZE = 5

export const useAchievementsStore = defineStore('achievements', () => {
  // Per-section state used by the grouped view
  const sectionState = ref({}) // { [key]: { items, page, hasMore, loading } }

  // Flat list used by feed / table / horizontal views
  const items = ref([])
  const allLoaded = ref(false)
  const loading = ref(false)
  const error = ref(null)

  function _ensureSection(key) {
    if (!sectionState.value[key]) {
      sectionState.value[key] = { items: [], page: 0, hasMore: true, loading: false }
    }
  }

  function _buildSectionParams(key, page, { search = '', type = '', status = '' } = {}) {
    const params = new URLSearchParams({ page, page_size: SECTION_PAGE_SIZE })
    if (key === 'unassigned') params.set('career_event__isnull', 'true')
    else params.set('career_event', key)
    if (search) params.set('search', search)
    if (type && type !== 'All') params.set('type', type)
    if (status && status !== 'All') params.set('status', status)
    return params
  }

  async function fetchSection(key, filters = {}) {
    _ensureSection(key)
    const s = sectionState.value[key]
    if (s.loading) return
    s.loading = true
    try {
      const data = await api.get(`/tracker/achievements/?${_buildSectionParams(key, 1, filters)}`)
      s.items = data.results
      s.page = 1
      s.hasMore = !!data.next
    } finally {
      s.loading = false
    }
  }

  async function loadMoreSection(key, filters = {}) {
    _ensureSection(key)
    const s = sectionState.value[key]
    if (s.loading || !s.hasMore) return
    s.loading = true
    try {
      const data = await api.get(`/tracker/achievements/?${_buildSectionParams(key, s.page + 1, filters)}`)
      s.items.push(...data.results)
      s.page++
      s.hasMore = !!data.next
    } finally {
      s.loading = false
    }
  }

  // Used by feed / table / horizontal views — loads everything
  async function fetchAll() {
    if (allLoaded.value) return
    loading.value = true
    error.value = null
    try {
      let path = '/tracker/achievements/?page_size=100'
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
      items.value = all
      allLoaded.value = true
    } catch (e) {
      error.value = e
    } finally {
      loading.value = false
    }
  }

  async function create(payload) {
    const created = await api.post('/tracker/achievements/', payload)
    // Prepend to flat list
    items.value.unshift(created)
    // Prepend to the relevant section (career_event is write_only, use career_event_detail)
    const key = created.career_event_detail?.id != null ? String(created.career_event_detail.id) : 'unassigned'
    _ensureSection(key)
    sectionState.value[key].items.unshift(created)
    return created
  }

  async function update(id, payload) {
    const updated = await api.patch(`/tracker/achievements/${id}/`, payload)
    const idx = items.value.findIndex((a) => a.id === id)
    if (idx !== -1) items.value[idx] = updated
    // Update in-place in whichever section currently holds this item
    for (const s of Object.values(sectionState.value)) {
      const si = s.items.findIndex((a) => a.id === id)
      if (si !== -1) {
        s.items[si] = updated
        break
      }
    }
    return updated
  }

  async function remove(id) {
    await api.delete(`/tracker/achievements/${id}/`)
    items.value = items.value.filter((a) => a.id !== id)
    for (const s of Object.values(sectionState.value)) {
      const si = s.items.findIndex((a) => a.id === id)
      if (si !== -1) {
        s.items.splice(si, 1)
        break
      }
    }
  }

  async function reorder(key, ids) {
    await api.post('/tracker/achievements/reorder/', { ids })
    const s = sectionState.value[key]
    if (s) s.items.sort((a, b) => ids.indexOf(a.id) - ids.indexOf(b.id))
  }

  return {
    items,
    sectionState,
    loading,
    error,
    fetchSection,
    loadMoreSection,
    fetchAll,
    create,
    update,
    remove,
    reorder,
  }
})
