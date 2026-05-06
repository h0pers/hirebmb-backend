import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/app/lib/api'
import { useAuthStore } from '@/app/stores/auth'
import { Feature } from '@/app/lib/features'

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

  function syncForbidden() {
    const auth = useAuthStore()
    forbidden.value = {
      overview: !auth.hasFeature(Feature.VIEW_ANALYTICS_OVERVIEW),
      timeline: !auth.hasFeature(Feature.VIEW_ANALYTICS_TIMELINE),
      skills: !auth.hasFeature(Feature.VIEW_ANALYTICS_SKILLS),
      comparison: !auth.hasFeature(Feature.VIEW_ANALYTICS_COMPARISON),
      portfolio: !auth.hasFeature(Feature.VIEW_ANALYTICS_PORTFOLIO),
    }
  }

  async function fetchOverview() {
    if (forbidden.value.overview) return
    overview.value = await api.get('/tracker/analytics/overview/')
  }

  async function fetchTimeline(grouping = 'month') {
    if (forbidden.value.timeline) return
    timeline.value = await api.get(`/tracker/analytics/timeline/?grouping=${grouping}`)
  }

  async function fetchSkills() {
    if (forbidden.value.skills) return
    skills.value = await api.get('/tracker/analytics/skills/')
  }

  async function fetchComparison(days = 30) {
    if (forbidden.value.comparison) return
    comparison.value = await api.get(`/tracker/analytics/compare-periods/?days=${days}`)
  }

  async function fetchPortfolio() {
    if (forbidden.value.portfolio) return
    portfolio.value = await api.get('/tracker/analytics/portfolio/')
  }

  async function fetchAll(grouping = 'month', days = 30) {
    syncForbidden()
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
    forbidden,
    fetchOverview,
    fetchTimeline,
    fetchSkills,
    fetchComparison,
    fetchPortfolio,
    fetchAll,
  }
})