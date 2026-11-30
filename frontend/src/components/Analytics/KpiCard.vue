<template>
  <div
    class="flex flex-col gap-1 rounded-md border bg-surface-white p-4"
    :class="clickable ? 'cursor-pointer hover:bg-surface-gray-1' : ''"
    @click="clickable && emit('click')"
  >
    <div class="truncate text-sm text-ink-gray-5">{{ label }}</div>
    <div class="text-2xl font-semibold text-ink-gray-9">{{ display }}</div>
    <div v-if="delta != null" class="text-xs" :class="good ? 'text-ink-green-3' : 'text-ink-red-3'">
      {{ delta > 0 ? '▲' : delta < 0 ? '▼' : '•' }} {{ Math.abs(delta) }}%
      <span class="text-ink-gray-5">{{ __('vs previous period') }}</span>
    </div>
    <div v-else-if="hint" class="text-xs text-ink-gray-5">{{ hint }}</div>
  </div>
</template>
<script setup>
import { FORMATS } from './analytics'
import { computed } from 'vue'

const props = defineProps({
  label: { type: String, required: true },
  value: { type: [Number, String], default: null },
  format: { type: String, default: 'number' },
  delta: { type: Number, default: null },
  // a lower value is better (e.g. unanswered calls)
  inverse: { type: Boolean, default: false },
  hint: { type: String, default: '' },
  clickable: { type: Boolean, default: false },
})
const emit = defineEmits(['click'])

const display = computed(() => (FORMATS[props.format] || FORMATS.number)(props.value))
const good = computed(() => (props.inverse ? props.delta <= 0 : props.delta >= 0))
</script>
