<script setup lang="ts">
import { onMounted, ref } from 'vue'

const isAnnual = ref(true)

function select(annual: boolean) {
  isAnnual.value = annual
  document.getElementById('pricing')?.classList.toggle('billing-annual', annual)
}

onMounted(() => {
  document.getElementById('pricing')?.classList.add('billing-annual')
})
</script>

<template>
  <div class="flex items-center justify-end gap-3">
    <div class="relative flex bg-secondary/30 border border-border rounded-full p-1 text-sm select-none">
      <div
        class="absolute top-1 bottom-1 left-1 rounded-full bg-card border border-border shadow-xs transition-transform duration-200 ease-out"
        style="width: calc(50% - 4px)"
        :class="isAnnual ? 'translate-x-full' : 'translate-x-0'"
        aria-hidden="true"
      />
      <button
        class="relative z-10 flex-1 px-5 py-1.5 rounded-full font-medium transition-colors duration-200 cursor-pointer"
        :class="!isAnnual ? 'text-foreground' : 'text-muted-foreground'"
        @click="select(false)"
      >
        Monthly
      </button>
      <button
        class="relative z-10 flex-1 px-5 py-1.5 rounded-full font-medium transition-colors duration-200 cursor-pointer"
        :class="isAnnual ? 'text-foreground' : 'text-muted-foreground'"
        @click="select(true)"
      >
        Annual
      </button>
    </div>
  </div>
</template>
