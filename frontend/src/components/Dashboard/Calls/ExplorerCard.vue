<template>
  <ChartCard
    :title="__('Explorer')"
    :subtitle="subtitle"
    :loading="data.loading && !data.data"
    :empty="data.data && !data.data.groups.length"
  >
    <template #actions>
      <FormControl v-model="state.metric" type="select" class="w-48" :options="metricOptions" />
      <FormControl v-model="state.group_by" type="select" class="w-40" :options="dimensionOptions" />
      <FormControl v-model="state.split_by" type="select" class="w-40" :options="splitOptions" />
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
    <CallsChart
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
// Free-form explorer: any metric per any dimension, optionally split by a second
// one. Aggregated on the server (get_breakdown, SQL GROUP BY); clicks open the
// calls behind a bar / slice / cell.
import CallsChart from './CallsChart.vue'
import ChartCard from './ChartCard.vue'
import DataTable from './DataTable.vue'
import { FORMATS, colorFor, openDrill, useCallsData } from './calls'
import { barOptions, donutOptions, heatmapOptions, lineOptions } from './chartOptions'
import { FormControl } from 'frappe-ui'
import { useStorage } from '@vueuse/core'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  filters: { type: Object, required: true },
  compare: { type: Boolean, default: false },
})
const router = useRouter()

const state = useStorage('callsDashboardExplorer', {
  metric: 'calls',
  group_by: 'agent',
  split_by: 'none',
  chart: 'hbar',
  sort: 'desc',
  top: '15',
})

const METRICS = {
  calls: { label: __('Calls'), format: 'number' },
  completed: { label: __('Completed Calls'), format: 'number' },
  no_answer: { label: __('No Answer'), format: 'number' },
  rate: { label: __('Answer Rate'), format: 'percent' },
  organizations: { label: __('Distinct Organizations'), format: 'number' },
  calls_per_organization: { label: __('Calls per Organization'), format: 'number' },
  avg_talk_time: { label: __('Avg. Talk Time'), format: 'duration' },
}
const DIMENSIONS = {
  agent: __('Agent'),
  status: __('Status'),
  type: __('Type'),
  organization: __('Organization'),
  day: __('Day'),
  hour: __('Hour'),
  weekday: __('Weekday'),
}
const metricOptions = Object.entries(METRICS).map(([value, m]) => ({ label: m.label, value }))
const dimensionOptions = Object.entries(DIMENSIONS).map(([value, label]) => ({ label: __('By {0}', [label]), value }))
const splitOptions = computed(() => [
  { label: __('No split'), value: 'none' },
  ...['status', 'type', 'agent']
    .filter((d) => d !== state.value.group_by)
    .map((d) => ({ label: __('Split by {0}', [DIMENSIONS[d]]), value: d })),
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
const topOptions = ['10', '15', '30', '0'].map((v) => ({ label: v === '0' ? __('All') : __('Top {0}', [v]), value: v }))

const splitBy = computed(() =>
  state.value.split_by && state.value.split_by !== 'none' && state.value.split_by !== state.value.group_by
    ? state.value.split_by
    : '',
)

const data = useCallsData('get_breakdown', () => ({
  filters: props.filters,
  metric: state.value.metric,
  group_by: state.value.group_by,
  split_by: splitBy.value || undefined,
  top: state.value.top,
  sort: state.value.sort,
  compare: props.compare ? 1 : 0,
}))

const metric = computed(() => METRICS[state.value.metric])
const format = (v) => FORMATS[metric.value.format](v)
const subtitle = computed(() =>
  [metric.value.label, DIMENSIONS[state.value.group_by], splitBy.value && DIMENSIONS[splitBy.value]]
    .filter(Boolean)
    .join(' · '),
)

const groups = computed(() => data.data?.groups || [])
const series = computed(() => data.data?.series || [])
const cellValue = (g, s) => {
  const cell = (data.data?.cells || []).find((c) => c.group === g.key && c.split === s.key)
  return cell ? cell.value : 0
}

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
      chartSeries.push({ name: __('Previous period'), values: groups.value.map((g) => g.previous ?? 0), color: '#C6CED6' })
    }
  }
  if (kind === 'line') return lineOptions({ categories, series: chartSeries, format })
  const additive = ['calls', 'completed', 'no_answer'].includes(state.value.metric)
  return barOptions({
    categories,
    series: chartSeries,
    horizontal: kind !== 'vbar',
    stacked: Boolean(splitBy.value) && additive,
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
  const cell = (data.data?.cells || []).find((c) => c.group === group.key && c.split === split.key)
  openDrill(cell?.drill || group.drill, router)
}

// table: one row per group; columns = the metric (+ previous) or one per split
const tableColumns = computed(() => {
  const first = { key: 'label', label: DIMENSIONS[state.value.group_by] }
  if (splitBy.value) {
    return [first, ...series.value.map((s) => ({ key: `s:${s.key}`, label: s.label, format: metric.value.format, align: 'right', heat: true }))]
  }
  const cols = [first, { key: 'value', label: metric.value.label, format: metric.value.format, align: 'right', heat: true }]
  if (props.compare) cols.push({ key: 'previous', label: __('Previous period'), format: metric.value.format, align: 'right' })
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
    return (data.data?.cells || []).find((c) => c.group === row.key && c.split === split?.key)?.drill || null
  }
  return row.drill
}
</script>
