<template>
  <ChartCard
    :title="title || __('Explorer')"
    :subtitle="subtitle"
    :loading="(data.loading && !data.data) || !info.data"
    :empty="data.data && !data.data.groups.length"
    :wide="wide"
  >
    <template #actions>
      <FormControl v-model="state.metric" type="select" class="w-48" :options="metricOptions" />
      <FormControl v-model="state.group_by" type="select" class="w-44" :options="dimensionOptions" />
      <FormControl v-model="state.split_by" type="select" class="w-44" :options="splitOptions" />
      <FormControl v-model="state.chart" type="select" class="w-40" :options="chartOptionsList" />
      <FormControl v-model="state.sort" type="select" class="w-32" :options="sortOptions" />
      <FormControl v-model="state.top" type="select" class="w-24" :options="topOptions" />
    </template>

    <DataTable
      v-if="state.chart === 'table'"
      :columns="tableColumns"
      :rows="tableRows"
      :drill="tableDrill"
    />
    <AnalyticsChart
      v-else
      :options="chartOptionsValue"
      :height="chartHeight"
      @select="onSelect"
    />
    <div v-if="data.data?.other" class="px-4 pb-3 text-sm text-ink-gray-5">
      {{ __('Other ({0} more): {1}', [data.data.other.count, format(data.data.other.value)]) }}
    </div>
  </ChartCard>
</template>
<script setup>
// Free-form explorer of a dataset of the analytics engine (crm.api.analytics): any
// metric per any dimension, optionally split by a second one, as a chart or a
// table. The metrics / dimensions come from the dataset (describe); aggregated on
// the server (breakdown); clicks open the rows behind a bar / slice / cell.
import AnalyticsChart from './AnalyticsChart.vue'
import ChartCard from './ChartCard.vue'
import DataTable from './DataTable.vue'
import { MUTED, colorFor, formatter, openDrill, useDataset } from './analytics'
import { barOptions, donutOptions, heatmapOptions, lineOptions } from './chartOptions'
import { FormControl } from 'frappe-ui'
import { useStorage } from '@vueuse/core'
import { computed, watch } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  // dataset name (crm_analytics_datasets hook)
  dataset: { type: String, required: true },
  filters: { type: Object, required: true },
  compare: { type: Boolean, default: false },
  title: { type: String, default: '' },
  // the explorer's choices are remembered under this key
  storageKey: { type: String, default: '' },
  // initial choices: {metric, group_by, split_by, chart, sort, top}
  defaults: { type: Object, default: () => ({}) },
  wide: { type: Boolean, default: true },
})
const router = useRouter()

const state = useStorage(props.storageKey || `analyticsExplorer:${props.dataset}`, {
  metric: '',
  group_by: '',
  split_by: 'none',
  chart: 'hbar',
  sort: 'desc',
  top: '15',
  ...props.defaults,
})

const info = useDataset(props.dataset, 'describe', () => ({}))
const metrics = computed(() => Object.fromEntries((info.data?.metrics || []).map((m) => [m.key, m])))
const dimensions = computed(() => Object.fromEntries((info.data?.dimensions || []).map((d) => [d.key, d])))

// unknown remembered choices (a metric / dimension removed since) fall back to the first
watch(
  () => info.data,
  (data) => {
    if (!data) return
    if (!metrics.value[state.value.metric]) state.value.metric = data.metrics[0]?.key
    if (!dimensions.value[state.value.group_by]) state.value.group_by = data.dimensions[0]?.key
    if (state.value.split_by !== 'none' && !dimensions.value[state.value.split_by]) state.value.split_by = 'none'
  },
  { immediate: true },
)

const metricOptions = computed(() => (info.data?.metrics || []).map((m) => ({ label: m.label, value: m.key })))
const dimensionOptions = computed(() =>
  (info.data?.dimensions || []).map((d) => ({ label: __('By {0}', [d.label]), value: d.key })),
)
const splitOptions = computed(() => [
  { label: __('No split'), value: 'none' },
  ...(info.data?.dimensions || [])
    .filter((d) => d.splittable && d.key !== state.value.group_by)
    .map((d) => ({ label: __('Split by {0}', [d.label]), value: d.key })),
])
const chartOptionsList = [
  { label: __('Horizontal bars'), value: 'hbar' },
  { label: __('Vertical bars'), value: 'vbar' },
  { label: __('Line'), value: 'line' },
  { label: __('Donut'), value: 'donut' },
  { label: __('Heatmap'), value: 'heatmap' },
  { label: __('Table'), value: 'table' },
]
const sortOptions = [
  { label: __('Highest'), value: 'desc' },
  { label: __('Lowest'), value: 'asc' },
  { label: __('A → Z'), value: 'alpha' },
]
const topOptions = ['10', '15', '30', '0'].map((v) => ({
  label: v === '0' ? __('All') : __('Top {0}', [v]),
  value: v,
}))

const splitBy = computed(() =>
  state.value.split_by && state.value.split_by !== 'none' && state.value.split_by !== state.value.group_by
    ? state.value.split_by
    : '',
)

const data = useDataset(props.dataset, 'breakdown', () => ({
  filters: props.filters,
  metric: state.value.metric || undefined,
  group_by: state.value.group_by || undefined,
  split_by: splitBy.value || undefined,
  top: state.value.top,
  sort: state.value.sort,
  compare: props.compare ? 1 : 0,
}))

const metric = computed(() => metrics.value[state.value.metric] || { label: '', format: 'number' })
const format = (v) => formatter(metric.value.format)(v)
const subtitle = computed(() =>
  [metric.value.label, dimensions.value[state.value.group_by]?.label, splitBy.value && dimensions.value[splitBy.value]?.label]
    .filter(Boolean)
    .join(' · '),
)

const groups = computed(() => data.data?.groups || [])
const series = computed(() => data.data?.series || [])
const cellOf = (g, s) => (data.data?.cells || []).find((c) => c.group === g.key && c.split === s.key)
const cellValue = (g, s) => cellOf(g, s)?.value ?? 0

const chartOptionsValue = computed(() => {
  const categories = groups.value.map((g) => g.label)
  const kind = state.value.chart
  if (kind === 'donut' && !splitBy.value) {
    return donutOptions({
      items: groups.value.map((g, i) => ({ name: g.label, value: g.value, color: colorFor(state.value.group_by, g.key, i) })),
      format,
    })
  }
  if (kind === 'heatmap' && splitBy.value) {
    const cells = []
    groups.value.forEach((g, y) => series.value.forEach((s, x) => cells.push([x, y, cellValue(g, s)])))
    return heatmapOptions({ xs: series.value.map((s) => s.label), ys: categories, data: cells, format })
  }
  let chartSeries
  if (splitBy.value) {
    chartSeries = series.value.map((s, i) => ({
      name: s.label,
      values: groups.value.map((g) => cellValue(g, s)),
      color: colorFor(splitBy.value, s.key, i),
    }))
  } else {
    chartSeries = [{ name: metric.value.label, values: groups.value.map((g) => g.value), color: '#318AD8' }]
    if (props.compare) {
      chartSeries.push({ name: __('Previous period'), values: groups.value.map((g) => g.previous ?? 0), color: MUTED })
    }
  }
  if (kind === 'line') return lineOptions({ categories, series: chartSeries, format })
  return barOptions({
    categories,
    series: chartSeries,
    horizontal: kind !== 'vbar',
    stacked: Boolean(splitBy.value) && Boolean(metric.value.additive),
    format,
  })
})

const chartHeight = computed(() =>
  ['hbar', 'heatmap'].includes(state.value.chart) ? Math.max(260, groups.value.length * 28 + 80) : 320,
)

function onSelect({ dataIndex, seriesIndex, data: point }) {
  if (state.value.chart === 'heatmap' && splitBy.value && Array.isArray(point?.value || point)) {
    const [x, y] = point.value || point
    return openCell(groups.value[y], series.value[x])
  }
  const group = groups.value[dataIndex]
  if (!group) return
  if (splitBy.value && seriesIndex != null && state.value.chart !== 'donut') {
    return openCell(group, series.value[seriesIndex])
  }
  openDrill(group.drill, router)
}

function openCell(group, split) {
  if (!group || !split) return
  openDrill(cellOf(group, split)?.drill || group.drill, router)
}

// table: one row per group; columns = the metric (+ previous) or one per split
const tableColumns = computed(() => {
  const first = { key: 'label', label: dimensions.value[state.value.group_by]?.label }
  const fmt = metric.value.format
  if (splitBy.value) {
    return [first, ...series.value.map((s) => ({ key: `s:${s.key}`, label: s.label, format: fmt, align: 'right', heat: true }))]
  }
  const cols = [first, { key: 'value', label: metric.value.label, format: fmt, align: 'right', heat: true }]
  if (props.compare) cols.push({ key: 'previous', label: __('Previous period'), format: fmt, align: 'right' })
  return cols
})
const tableRows = computed(() =>
  groups.value.map((g) => {
    const row = { ...g }
    for (const s of series.value) row[`s:${s.key}`] = cellValue(g, s)
    return row
  }),
)
function tableDrill(row, col) {
  if (col.key.startsWith('s:')) {
    const split = series.value.find((s) => `s:${s.key}` === col.key)
    return (split && cellOf(row, split)?.drill) || null
  }
  return row.drill
}
</script>
