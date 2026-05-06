<script setup>
import { Toaster } from '@/components/ui/sonner'
</script>

<template>
  <RouterView />
  <Toaster position="bottom-right" close-button close-button-position="top-right" rich-colors />
</template>
