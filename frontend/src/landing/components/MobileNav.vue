<script setup>
import { ref } from 'vue'

const open = ref(false)
</script>

<template>
  <div class="md:hidden">
    <!-- Hamburger button -->
    <button
      class="p-2 text-muted-foreground hover:text-foreground transition-colors"
      :aria-expanded="open"
      aria-label="Toggle navigation menu"
      @click="open = !open"
    >
      <svg
        v-if="!open"
        xmlns="http://www.w3.org/2000/svg"
        width="22"
        height="22"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <line x1="4" y1="6" x2="20" y2="6" />
        <line x1="4" y1="12" x2="20" y2="12" />
        <line x1="4" y1="18" x2="20" y2="18" />
      </svg>
      <svg
        v-else
        xmlns="http://www.w3.org/2000/svg"
        width="22"
        height="22"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <line x1="18" y1="6" x2="6" y2="18" />
        <line x1="6" y1="6" x2="18" y2="18" />
      </svg>
    </button>

    <!-- Dropdown menu -->
    <Transition
      enter-active-class="transition-all duration-200 ease-out"
      enter-from-class="opacity-0 -translate-y-2"
      enter-to-class="opacity-100 translate-y-0"
      leave-active-class="transition-all duration-150 ease-in"
      leave-from-class="opacity-100 translate-y-0"
      leave-to-class="opacity-0 -translate-y-2"
    >
      <nav
        v-if="open"
        class="absolute top-16 left-0 right-0 bg-background border-b border-border px-6 py-4 flex flex-col gap-4"
        aria-label="Mobile navigation"
      >
        <a
          href="#features"
          class="text-sm text-muted-foreground hover:text-foreground transition-colors py-1"
          @click="open = false"
          >Features</a
        >
        <a
          href="#how-it-works"
          class="text-sm text-muted-foreground hover:text-foreground transition-colors py-1"
          @click="open = false"
          >How it works</a
        >
        <a
          href="#pricing"
          class="text-sm text-muted-foreground hover:text-foreground transition-colors py-1"
          @click="open = false"
          >Pricing</a
        >
        <hr class="border-border" />
        <a href="/app/" class="text-sm text-muted-foreground hover:text-foreground transition-colors py-1">Log in</a>
        <a href="/app/signup" class="btn btn-primary btn-md w-full justify-center">Get started</a>
      </nav>
    </Transition>
  </div>
</template>
