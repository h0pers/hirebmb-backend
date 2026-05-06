<script setup>
import { ref, computed } from 'vue'
import { VisArea, VisAxis, VisLine, VisXYContainer } from '@unovis/vue'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import {
  ChartContainer,
  ChartCrosshair,
  ChartTooltip,
  ChartTooltipContent,
  componentToString,
} from '@/components/ui/chart'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'

const chartData = [
  { date: new Date('2025-12-20'), achievements: 1 },
  { date: new Date('2025-12-21'), achievements: 0 },
  { date: new Date('2025-12-22'), achievements: 2 },
  { date: new Date('2025-12-23'), achievements: 0 },
  { date: new Date('2025-12-24'), achievements: 1 },
  { date: new Date('2025-12-25'), achievements: 0 },
  { date: new Date('2025-12-26'), achievements: 3 },
  { date: new Date('2025-12-27'), achievements: 1 },
  { date: new Date('2025-12-28'), achievements: 0 },
  { date: new Date('2025-12-29'), achievements: 2 },
  { date: new Date('2025-12-30'), achievements: 0 },
  { date: new Date('2025-12-31'), achievements: 1 },
  { date: new Date('2026-01-01'), achievements: 0 },
  { date: new Date('2026-01-02'), achievements: 2 },
  { date: new Date('2026-01-03'), achievements: 1 },
  { date: new Date('2026-01-04'), achievements: 0 },
  { date: new Date('2026-01-05'), achievements: 3 },
  { date: new Date('2026-01-06'), achievements: 7 },
  { date: new Date('2026-01-07'), achievements: 1 },
  { date: new Date('2026-01-08'), achievements: 0 },
  { date: new Date('2026-01-09'), achievements: 2 },
  { date: new Date('2026-01-10'), achievements: 1 },
  { date: new Date('2026-01-11'), achievements: 0 },
  { date: new Date('2026-01-12'), achievements: 1 },
  { date: new Date('2026-01-13'), achievements: 3 },
  { date: new Date('2026-01-14'), achievements: 2 },
  { date: new Date('2026-01-15'), achievements: 5 },
  { date: new Date('2026-01-16'), achievements: 0 },
  { date: new Date('2026-01-17'), achievements: 1 },
  { date: new Date('2026-01-18'), achievements: 0 },
  { date: new Date('2026-01-19'), achievements: 2 },
  { date: new Date('2026-01-20'), achievements: 1 },
  { date: new Date('2026-01-21'), achievements: 6 },
  { date: new Date('2026-01-22'), achievements: 0 },
  { date: new Date('2026-01-23'), achievements: 1 },
  { date: new Date('2026-01-24'), achievements: 2 },
  { date: new Date('2026-01-25'), achievements: 0 },
  { date: new Date('2026-01-26'), achievements: 3 },
  { date: new Date('2026-01-27'), achievements: 1 },
  { date: new Date('2026-01-28'), achievements: 0 },
  { date: new Date('2026-01-29'), achievements: 2 },
  { date: new Date('2026-01-30'), achievements: 1 },
  { date: new Date('2026-01-31'), achievements: 0 },
  { date: new Date('2026-02-01'), achievements: 1 },
  { date: new Date('2026-02-02'), achievements: 3 },
  { date: new Date('2026-02-03'), achievements: 0 },
  { date: new Date('2026-02-04'), achievements: 2 },
  { date: new Date('2026-02-05'), achievements: 1 },
  { date: new Date('2026-02-06'), achievements: 0 },
  { date: new Date('2026-02-07'), achievements: 5 },
  { date: new Date('2026-02-08'), achievements: 1 },
  { date: new Date('2026-02-09'), achievements: 0 },
  { date: new Date('2026-02-10'), achievements: 2 },
  { date: new Date('2026-02-11'), achievements: 1 },
  { date: new Date('2026-02-12'), achievements: 3 },
  { date: new Date('2026-02-13'), achievements: 0 },
  { date: new Date('2026-02-14'), achievements: 1 },
  { date: new Date('2026-02-15'), achievements: 0 },
  { date: new Date('2026-02-16'), achievements: 2 },
  { date: new Date('2026-02-17'), achievements: 8 },
  { date: new Date('2026-02-18'), achievements: 1 },
  { date: new Date('2026-02-19'), achievements: 0 },
  { date: new Date('2026-02-20'), achievements: 2 },
  { date: new Date('2026-02-21'), achievements: 1 },
  { date: new Date('2026-02-22'), achievements: 0 },
  { date: new Date('2026-02-23'), achievements: 3 },
  { date: new Date('2026-02-24'), achievements: 1 },
  { date: new Date('2026-02-25'), achievements: 0 },
  { date: new Date('2026-02-26'), achievements: 2 },
  { date: new Date('2026-02-27'), achievements: 1 },
  { date: new Date('2026-02-28'), achievements: 6 },
  { date: new Date('2026-03-01'), achievements: 0 },
  { date: new Date('2026-03-02'), achievements: 1 },
  { date: new Date('2026-03-03'), achievements: 3 },
  { date: new Date('2026-03-04'), achievements: 0 },
  { date: new Date('2026-03-05'), achievements: 2 },
  { date: new Date('2026-03-06'), achievements: 1 },
  { date: new Date('2026-03-07'), achievements: 0 },
  { date: new Date('2026-03-08'), achievements: 5 },
  { date: new Date('2026-03-09'), achievements: 1 },
  { date: new Date('2026-03-10'), achievements: 0 },
  { date: new Date('2026-03-11'), achievements: 2 },
  { date: new Date('2026-03-12'), achievements: 1 },
  { date: new Date('2026-03-13'), achievements: 0 },
  { date: new Date('2026-03-14'), achievements: 3 },
  { date: new Date('2026-03-15'), achievements: 1 },
  { date: new Date('2026-03-16'), achievements: 0 },
  { date: new Date('2026-03-17'), achievements: 2 },
  { date: new Date('2026-03-18'), achievements: 7 },
  { date: new Date('2026-03-19'), achievements: 1 },
]

const chartConfig = {
  achievements: {
    label: 'Achievements',
    color: 'var(--primary)',
  },
}

const svgDefs = `
  <linearGradient id="fillAchievements" x1="0" y1="0" x2="0" y2="1">
    <stop
      offset="5%"
      stop-color="var(--color-achievements)"
      stop-opacity="0.8"
    />
    <stop
      offset="95%"
      stop-color="var(--color-achievements)"
      stop-opacity="0.1"
    />
  </linearGradient>
`

const timeRange = ref('90d')

const filterRange = computed(() => {
  return chartData.filter((item) => {
    const date = new Date(item.date)
    const referenceDate = new Date('2026-03-19')
    let daysToSubtract = 90
    if (timeRange.value === '30d') {
      daysToSubtract = 30
    } else if (timeRange.value === '7d') {
      daysToSubtract = 7
    }
    const startDate = new Date(referenceDate)
    startDate.setDate(startDate.getDate() - daysToSubtract)
    return date >= startDate
  })
})
</script>

<template>
  <Card class="pt-0">
    <CardHeader class="flex items-center gap-2 space-y-0 border-b py-5 sm:flex-row">
      <div class="grid flex-1 gap-1">
        <CardTitle>Achievements Over Time</CardTitle>
        <CardDescription> Your win logging activity for the last 3 months </CardDescription>
      </div>
      <Select v-model="timeRange">
        <SelectTrigger class="hidden w-[160px] rounded-lg sm:ml-auto sm:flex" aria-label="Select a value">
          <SelectValue placeholder="Last 3 months" />
        </SelectTrigger>
        <SelectContent class="rounded-xl">
          <SelectItem value="90d" class="rounded-lg"> Last 3 months </SelectItem>
          <SelectItem value="30d" class="rounded-lg"> Last 30 days </SelectItem>
          <SelectItem value="7d" class="rounded-lg"> Last 7 days </SelectItem>
        </SelectContent>
      </Select>
    </CardHeader>
    <CardContent class="px-2 pt-4 sm:px-6 sm:pt-6 pb-4">
      <ChartContainer :config="chartConfig" class="aspect-auto h-[250px] w-full" :cursor="false">
        <VisXYContainer :data="filterRange" :svg-defs="svgDefs" :margin="{ left: -40 }" :y-domain="[0, 10]">
          <VisArea :x="(d) => d.date" :y="(d) => d.achievements" color="url(#fillAchievements)" :opacity="0.6" />
          <VisLine
            :x="(d) => d.date"
            :y="(d) => d.achievements"
            :color="chartConfig.achievements.color"
            :line-width="1"
          />
          <VisAxis
            type="x"
            :x="(d) => d.date"
            :tick-line="false"
            :domain-line="false"
            :grid-line="false"
            :num-ticks="6"
            :tick-format="
              (d) => {
                const date = new Date(d)
                return date.toLocaleDateString('en-US', {
                  month: 'short',
                  day: 'numeric',
                })
              }
            "
          />
          <VisAxis type="y" :num-ticks="3" :tick-line="false" :domain-line="false" />
          <ChartTooltip />
          <ChartCrosshair
            :template="
              componentToString(chartConfig, ChartTooltipContent, {
                labelFormatter: (d) => {
                  return new Date(d).toLocaleDateString('en-US', {
                    month: 'short',
                    day: 'numeric',
                  })
                },
              })
            "
            :color="() => chartConfig.achievements.color"
          />
        </VisXYContainer>
      </ChartContainer>
    </CardContent>
  </Card>
</template>
