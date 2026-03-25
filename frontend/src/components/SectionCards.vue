<script setup>
import { IconFlame, IconTrendingUp } from '@tabler/icons-vue'
import { Badge } from '@/components/ui/badge'
import { Card, CardAction, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card'
</script>

<template>
  <div
    class="*:data-[slot=card]:from-primary/5 *:data-[slot=card]:to-card dark:*:data-[slot=card]:bg-card grid grid-cols-1 gap-4 px-4 *:data-[slot=card]:bg-gradient-to-t *:data-[slot=card]:shadow-xs lg:px-6 @xl/main:grid-cols-2 @5xl/main:grid-cols-4"
  >
    <Card class="@container/card">
      <CardHeader>
        <CardDescription>Wins This Month</CardDescription>
        <CardTitle class="text-2xl font-semibold tabular-nums @[250px]/card:text-3xl"> 12 </CardTitle>
        <CardAction>
          <Badge variant="outline">
            <IconTrendingUp />
            +3 vs last month
          </Badge>
        </CardAction>
      </CardHeader>
      <CardFooter class="flex-col items-start gap-1.5 text-sm">
        <div class="line-clamp-1 flex gap-2 font-medium">Trending up this month <IconTrendingUp class="size-4" /></div>
        <div class="text-muted-foreground">Keep logging your wins</div>
      </CardFooter>
    </Card>
    <Card class="@container/card">
      <CardHeader>
        <CardDescription>Current Streak</CardDescription>
        <CardTitle class="text-2xl font-semibold tabular-nums @[250px]/card:text-3xl"> 7 days </CardTitle>
        <CardAction>
          <Badge variant="outline">
            <IconFlame />
            Personal best!
          </Badge>
        </CardAction>
      </CardHeader>
      <CardFooter class="flex-col items-start gap-1.5 text-sm">
        <div class="line-clamp-1 flex gap-2 font-medium">On a roll <IconFlame class="size-4" /></div>
        <div class="text-muted-foreground">Log daily to maintain your streak</div>
      </CardFooter>
    </Card>
    <Card class="@container/card">
      <CardHeader>
        <CardDescription>Skills Tracked</CardDescription>
        <CardTitle class="text-2xl font-semibold tabular-nums @[250px]/card:text-3xl"> 8 </CardTitle>
        <CardAction>
          <Badge variant="outline">
            <IconTrendingUp />
            +2 new
          </Badge>
        </CardAction>
      </CardHeader>
      <CardFooter class="flex-col items-start gap-1.5 text-sm">
        <div class="line-clamp-1 flex gap-2 font-medium">Growing skill breadth <IconTrendingUp class="size-4" /></div>
        <div class="text-muted-foreground">Across all your achievements</div>
      </CardFooter>
    </Card>
    <Card class="@container/card">
      <CardHeader>
        <CardDescription>Promo Readiness</CardDescription>
        <CardTitle class="text-2xl font-semibold tabular-nums @[250px]/card:text-3xl"> 74% </CardTitle>
        <CardAction>
          <Badge variant="outline">
            <IconTrendingUp />
            ↑ 8pts
          </Badge>
        </CardAction>
      </CardHeader>
      <CardFooter class="flex-col items-start gap-1.5 text-sm">
        <div class="line-clamp-1 flex gap-2 font-medium">Strong upward trend <IconTrendingUp class="size-4" /></div>
        <div class="text-muted-foreground">Keep logging to level up</div>
      </CardFooter>
    </Card>
  </div>
</template>
