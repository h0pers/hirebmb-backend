import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api, isForbidden } from '@/app/lib/api'

export const useAnalyticsStore = defineStore('analytics', () => {
  const overview = ref(null)
  const timeline = ref([])
  const skills = ref([])
  const comparison = ref(null)
  const portfolio = ref(null)
  const loading = ref(false)
  const error = ref(null)

  const forbidden = ref({
    overview: false,
    timeline: false,
    skills: false,
    comparison: false,
    portfolio: false,
  })

  function resetForbidden() {
    forbidden.value = {
      overview: false,
      timeline: false,
      skills: false,
      comparison: false,
      portfolio: false,
    }
  }

  async function fetchOverview() {
    try {
      overview.value = await api.get('/tracker/analytics/overview/')
    } catch (e) {
      if (isForbidden(e)) forbidden.value.overview = true
      else throw e
    }
  }

  async function fetchTimeline(grouping = 'month') {
    try {
      timeline.value = await api.get(`/tracker/analytics/timeline/?grouping=${grouping}`)
    } catch (e) {
      if (isForbidden(e)) forbidden.value.timeline = true
      else throw e
    }
  }

  async function fetchSkills() {
    try {
      skills.value = await api.get('/tracker/analytics/skills/')
    } catch (e) {
      if (isForbidden(e)) forbidden.value.skills = true
      else throw e
    }
  }

  async function fetchComparison(days = 30) {
    try {
      comparison.value = await api.get(`/tracker/analytics/compare-periods/?days=${days}`)
    } catch (e) {
      if (isForbidden(e)) forbidden.value.comparison = true
      else throw e
    }
  }

  async function fetchPortfolio() {
    try {
      portfolio.value = await api.get('/tracker/analytics/portfolio/')
    } catch (e) {
      if (isForbidden(e)) forbidden.value.portfolio = true
      else throw e
    }
  }

  async function fetchAll(grouping = 'month', days = 30) {
    loading.value = true
    error.value = null
    resetForbidden()
    try {
      await Promise.all([
        fetchOverview(),
        fetchTimeline(grouping),
        fetchSkills(),
        fetchComparison(days),
        fetchPortfolio(),
      ])
    } catch (e) {
      error.value = e
    } finally {
      loading.value = false
    }
  }

  return {
    overview,
    timeline,
    skills,
    comparison,
    portfolio,
    loading,
    error,
    forbidden,
    fetchOverview,
    fetchTimeline,
    fetchSkills,
    fetchComparison,
    fetchPortfolio,
    fetchAll,
  }
})
