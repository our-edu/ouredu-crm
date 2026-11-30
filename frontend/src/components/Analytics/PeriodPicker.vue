<template>
  <div class="flex items-center gap-2">
    <FormControl
      :modelValue="modelValue.preset"
      type="select"
      class="w-40"
      :options="presetOptions"
      @update:modelValue="(preset) => update({ preset })"
    />
    <DateRangePicker
      v-if="modelValue.preset === 'custom'"
      class="!w-56"
      :value="modelValue.range"
      variant="outline"
      :placeholder="__('Period')"
      :formatter="formatRange"
      @change="(range) => update({ range })"
    />
  </div>
</template>
<script setup>
// Period of a dashboard: a preset (last 30 days, this month, all time ...) or a
// custom range. v-model: {preset, range: "from,to"}; use periodDates() for the dates.
import { formatRange } from '@/utils/dashboard'
import { DateRangePicker, FormControl } from 'frappe-ui'

const props = defineProps({
  modelValue: { type: Object, required: true },
  // presets to offer (keys of PRESETS)
  presets: {
    type: Array,
    default: () => ['last_7', 'last_30', 'last_90', 'this_month', 'last_month', 'this_year', 'all', 'custom'],
  },
})
const emit = defineEmits(['update:modelValue'])

const presetOptions = props.presets.map((key) => ({ label: PRESET_LABELS[key](), value: key }))

function update(change) {
  emit('update:modelValue', { ...props.modelValue, ...change })
}
</script>
<script>
const PRESET_LABELS = {
  today: () => __('Today'),
  last_7: () => __('Last 7 Days'),
  last_30: () => __('Last 30 Days'),
  last_90: () => __('Last 90 Days'),
  this_month: () => __('This Month'),
  last_month: () => __('Last Month'),
  this_year: () => __('This Year'),
  all: () => __('All Time'),
  custom: () => __('Custom Range'),
}

const iso = (d) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`

// {from_date, to_date} of a period (nulls = all time)
export function periodDates({ preset, range } = {}) {
  const today = new Date()
  const daysAgo = (n) => new Date(today.getFullYear(), today.getMonth(), today.getDate() - n)
  switch (preset) {
    case 'today':
      return { from_date: iso(today), to_date: iso(today) }
    case 'last_7':
      return { from_date: iso(daysAgo(6)), to_date: iso(today) }
    case 'last_30':
      return { from_date: iso(daysAgo(29)), to_date: iso(today) }
    case 'last_90':
      return { from_date: iso(daysAgo(89)), to_date: iso(today) }
    case 'this_month':
      return { from_date: iso(new Date(today.getFullYear(), today.getMonth(), 1)), to_date: iso(today) }
    case 'last_month':
      return {
        from_date: iso(new Date(today.getFullYear(), today.getMonth() - 1, 1)),
        to_date: iso(new Date(today.getFullYear(), today.getMonth(), 0)),
      }
    case 'this_year':
      return { from_date: iso(new Date(today.getFullYear(), 0, 1)), to_date: iso(today) }
    case 'custom': {
      const [from_date, to_date] = (range || '').split(',')
      return from_date ? { from_date, to_date: to_date || from_date } : { from_date: null, to_date: null }
    }
    default:
      return { from_date: null, to_date: null }
  }
}
</script>
