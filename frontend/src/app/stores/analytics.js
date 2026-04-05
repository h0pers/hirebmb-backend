import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/app/lib/api'

export const useAnalyticsStore = defineStore('analytics', () => {
  const overview = ref(null)
  const timeline = ref([])
  const skills = ref([])
  const comparison = ref(null)
  const portfolio = ref(null)
  const loading = ref(false)
  const error = ref(null)

  async function fetchOverview() {
    const data = await api.get('/tracker/analytics/overview/')
    overview.value = data
  }

  async function fetchTimeline(grouping = 'month') {
    const data = await api.get(`/tracker/analytics/timeline/?grouping=${grouping}`)
    timeline.value = data
  }

  async function fetchSkills() {
    const data = await api.get('/tracker/analytics/skills/')
    skills.value = data
  }

  async function fetchComparison(days = 30) {
    const data = await api.get(`/tracker/analytics/compare-periods/?days=${days}`)
    comparison.value = data
  }

  async function fetchPortfolio() {
    const data = await api.get('/tracker/analytics/portfolio/')
    portfolio.value = data
  }

  async function fetchAll(grouping = 'month', days = 30) {
    loading.value = true
    error.value = null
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
    fetchOverview,
    fetchTimeline,
    fetchSkills,
    fetchComparison,
    fetchPortfolio,
    fetchAll,
  }
})