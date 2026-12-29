<template>
  <!-- frappe-ui's solid Badge has tinted text and a light blue: not strong enough here -->
  <span
    v-if="type && solid"
    class="inline-flex h-6 select-none items-center whitespace-nowrap rounded-full px-2.5 text-sm font-semibold text-white"
    :class="type === 'B2B' ? 'bg-blue-600' : 'bg-red-600'"
  >
    {{ type }}
  </span>
  <Badge
    v-else-if="type"
    variant="subtle"
    :size="size"
    :theme="type === 'B2B' ? 'blue' : 'red'"
    :label="type"
  />
</template>
<script setup>
// Type of a marketing lead (or of its form): B2B in blue, B2C in red
import { Badge } from 'frappe-ui'

defineProps({
  type: { type: String, default: '' },
  size: { type: String, default: 'md' },
  // white text on the full color, to stand out in a page header
  solid: { type: Boolean, default: false },
})
</script>
