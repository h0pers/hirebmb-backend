import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '@/app/lib/api'
import { Metric, useQuotasStore } from '@/app/stores/quotas'

const SECTION_PAGE_SIZE = 5
const BULK_PAGE_SIZE = 25

export const useAchievementsStore = defineStore('achievements', () => {
  // Per-section state used by the grouped view
  const sectionState = ref({}) // { [key]: { items, page, hasMore, loading } }

  // Flat list used by feed / table / horizontal views
  const items = ref([])
  const totalCount = ref(0)
  const allLoaded = ref(false)
  const loading = ref(false)
  const error = ref(null)

  const availableTags = ref([])
  const stats = ref(null)

  const isLimitReached = computed(() => {
    const quotas = useQuotasStore()
    const q = quotas.get(Metric.ACHIEVEMENTS)
    return q ? q.is_exhausted : false
  })

  // Generation counters prevent stale responses from overwriting newer fetches
  const _sectionGen = {}
  let _fetchAllGen = 0

  async function fetchTags() {
    availableTags.value = await api.get('/tracker/achievements/tags/')
  }

  async function fetchStats(filters = {}) {
    const { search = '', type = [], status = [], tags = [], completionDateFrom = '', completionDateTo = '' } = filters
    const params = new URLSearchParams()
    if (search) params.set('search', search)
    type.forEach((t) => params.append('type', t))
    status.forEach((s) => params.append('status', s))
    tags.forEach((slug) => params.append('tags_any', slug))
    if (completionDateFrom) params.set('completion_date_after', completionDateFrom)
    if (completionDateTo) params.set('completion_date_before', completionDateTo)
    stats.value = await api.get(`/tracker/achievements/stats/?${params}`)
  }

  function _ensureSection(key) {
    if (!sectionState.value[key]) {
      sectionState.value[key] = { items: [], page: 0, hasMore: true, loading: false }
    }
  }

  function _buildSectionParams(
    key,
    page,
    { search = '', type = [], status = [], tags = [], completionDateFrom = '', completionDateTo = '' } = {},
  ) {
    const params = new URLSearchParams({ page, page_size: SECTION_PAGE_SIZE })
    if (key === 'unassigned') params.set('career_event__isnull', 'true')
    else params.set('career_event', key)
    if (search) params.set('search', search)
    type.forEach((t) => params.append('type', t))
    status.forEach((s) => params.append('status', s))
    tags.forEach((slug) => params.append('tags_any', slug))
    if (completionDateFrom) params.set('completion_date_after', completionDateFrom)
    if (completionDateTo) params.set('completion_date_before', completionDateTo)
    return params
  }

  async function fetchSection(key, filters = {}) {
    _ensureSection(key)
    const s = sectionState.value[key]
    const gen = (_sectionGen[key] = (_sectionGen[key] ?? 0) + 1)
    s.loading = true
    try {
      const data = await api.get(`/tracker/achievements/?${_buildSectionParams(key, 1, filters)}`)
      if (_sectionGen[key] !== gen) return // superseded by a newer fetch
      s.items = data.results
      s.page = 1
      s.hasMore = !!data.next
    } finally {
      if (_sectionGen[key] === gen) s.loading = false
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

  // Used by bulk table view — fetches a single paginated page
  async function fetchAll(filters = {}, page = 1) {
    const gen = ++_fetchAllGen
    loading.value = true
    error.value = null
    try {
      const { search = '', type = [], status = [], tags = [], completionDateFrom = '', completionDateTo = '' } = filters
      const params = new URLSearchParams({ page, page_size: BULK_PAGE_SIZE })
      if (search) params.set('search', search)
      type.forEach((t) => params.append('type', t))
      status.forEach((s) => params.append('status', s))
      tags.forEach((slug) => params.append('tags_any', slug))
      if (completionDateFrom) params.set('completion_date_after', completionDateFrom)
      if (completionDateTo) params.set('completion_date_before', completionDateTo)
      const data = await api.get(`/tracker/achievements/?${params}`)
      if (_fetchAllGen !== gen) return // superseded by a newer fetch
      items.value = data.results
      totalCount.value = data.count
      allLoaded.value = true
    } catch (e) {
      if (_fetchAllGen === gen) error.value = e
    } finally {
      if (_fetchAllGen === gen) loading.value = false
    }
  }

  async function create(payload) {
    const created = await api.post('/tracker/achievements/', payload)
    // Prepend to flat list
    items.value.unshift(created)
    const key = created.career_event != null ? String(created.career_event) : 'unassigned'
    _ensureSection(key)
    sectionState.value[key].items.unshift(created)
    useQuotasStore().fetch()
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
    useQuotasStore().fetch()
  }

  async function reorder(key, ids) {
    await api.post('/tracker/achievements/reorder/', { ids })
    const s = sectionState.value[key]
    if (s) s.items.sort((a, b) => ids.indexOf(a.id) - ids.indexOf(b.id))
  }

  function resetSection(key) {
    if (sectionState.value[key]) {
      sectionState.value[key] = { items: [], page: 0, hasMore: true, loading: false }
    }
  }

  function resetAllSections() {
    for (const key of Object.keys(sectionState.value)) {
      sectionState.value[key] = { items: [], page: 0, hasMore: true, loading: false }
    }
  }

  async function batch(updateItems, deleteIds) {
    const result = await api.post('/tracker/achievements/batch/', {
      update: updateItems,
      delete: deleteIds,
    })
    for (const updated of result.updated) {
      const idx = items.value.findIndex((a) => a.id === updated.id)
      if (idx !== -1) items.value[idx] = updated
      for (const s of Object.values(sectionState.value)) {
        const si = s.items.findIndex((a) => a.id === updated.id)
        if (si !== -1) {
          s.items[si] = updated
          break
        }
      }
    }
    const deletedSet = new Set(deleteIds)
    items.value = items.value.filter((a) => !deletedSet.has(a.id))
    for (const s of Object.values(sectionState.value)) {
      s.items = s.items.filter((a) => !deletedSet.has(a.id))
    }
    if (deleteIds.length) useQuotasStore().fetch()
    return result
  }

  return {
    items,
    totalCount,
    allLoaded,
    sectionState,
    availableTags,
    stats,
    loading,
    error,
    fetchSection,
    loadMoreSection,
    fetchAll,
    fetchTags,
    fetchStats,
    create,
    update,
    remove,
    reorder,
    batch,
    resetSection,
    resetAllSections,
    isLimitReached,
    BULK_PAGE_SIZE,
  }
})
