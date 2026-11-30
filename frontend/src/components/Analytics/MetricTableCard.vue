<template>
  <ChartCard
    :title="title"
    :subtitle="subtitle"
    :loading="data.loading && !data.data"
    :empty="data.data && !data.data.rows.length"
    :wide="wide"
  >
    <template #actions><slot name="actions" /></template>
    <DataTable :columns="columns" :rows="rows" :totals="totals" :drill="cellDrill" />
    <div v-if="hidden > 0" class="px-4 py-2 text-sm text-ink-gray-5">
      {{ __('{0} more not shown', [hidden]) }}
    </div>
  </ChartCard>
</template>
<script setup>
// Several metrics per group of a dimension (crm.api.analytics.table), with totals.
// A number opens the group's rows; the group's name emits `open` (e.g. to drill
// into it on the dashboard) when `openable`, else opens its rows too.
import ChartCard from './ChartCard.vue'
import DataTable from './DataTable.vue'
import { useDataset } from './analytics'
import { computed } from 'vue'

const props = defineProps({
  dataset: { type: String, required: true },
  filters: { type: Object, required: true },
  groupBy: { type: String, required: true },
  metrics: { type: Array, required: true },
  sortBy: { type: String, default: '' },
  top: { type: [Number, String], default: 50 },
  // a "Share" column: each group's part of the total of this metric
  shareOf: { type: String, default: '' },
  // metrics shaded by their value
  heat: { type: Array, default: () => [] },
  openable: { type: Boolean, default: false },
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  wide: { type: Boolean, default: true },
})
const emit = defineEmits(['open'])

const data = useDataset(props.dataset, 'table', () => ({
  filters: props.filters,
  group_by: props.groupBy,
  metrics: JSON.stringify(props.metrics),
  sort_by: props.sortBy || undefined,
  top: props.top,
}))

const columns = computed(() => {
  const cols = [{ key: 'label', label: data.data?.group_label || '', wrap: true }]
  for (const m of data.data?.metrics || []) {
    cols.push({ key: m.key, label: m.label, format: m.format, align: 'right', heat: props.heat.includes(m.key) })
    if (m.key === props.shareOf) cols.push({ key: '_share', label: __('Share'), format: 'percent', align: 'right' })
  }
  return cols
})
const rows = computed(() => {
  const total = data.data?.totals?.[props.shareOf]
  return (data.data?.rows || []).map((r) => ({
    ...r,
    _share: props.shareOf && total ? (100 * r[props.shareOf]) / total : null,
  }))
})
const totals = computed(() => (data.data ? { ...data.data.totals, _share: props.shareOf ? 100 : null } : null))
const hidden = computed(() => (data.data ? data.data.total_rows - data.data.rows.length : 0))

function cellDrill(row, col) {
  if (col.key === '_share') return null
  if (col.key === 'label' && props.openable && row.key != null) return () => emit('open', row)
  return row.drill
}
</script>
