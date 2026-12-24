<template>
  <Badge
    v-if="type"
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
})
</script>
