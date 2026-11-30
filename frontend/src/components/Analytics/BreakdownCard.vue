<template>
  <ChartCard
    :title="title"
    :subtitle="subtitle"
    :loading="data.loading && !data.data"
    :empty="data.data && !data.data.groups.length"
    :wide="wide"
  >
    <template #actions><slot name="actions" /></template>
    <AnalyticsChart :options="options" :height="chartHeight" @select="onSelect" />
    <div v-if="data.data?.other" class="px-4 pb-3 text-sm text-ink-gray-5">
      {{ __('Other ({0} more): {1}', [data.data.other.count, format(data.data.other.value)]) }}
    </div>
  </ChartCard>
</template>
<script setup>
// One breakdown of a dataset (crm.api.analytics.breakdown): a metric per group of a
// dimension, optionally split by a second one, as bars / donut / line / heatmap.
// A click opens the rows behind the bar / slice / cell.
import AnalyticsChart from './AnalyticsChart.vue'
import ChartCard from './ChartCard.vue'
import { MUTED, colorFor, formatter, openDrill, useDataset } from './analytics'
import { barOptions, donutOptions, heatmapOptions, lineOptions } from './chartOptions'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  dataset: { type: String, required: true },
  filters: { type: Object, required: true },
  metric: { type: String, required: true },
  groupBy: { type: String, required: true },
  splitBy: { type: String, default: '' },
  // hbar | vbar | donut | line | heatmap (needs splitBy)
  chart: { type: String, default: 'hbar' },
  top: { type: [Number, String], default: 10 },
  sort: { type: String, default: 'desc' },
  compare: { type: Boolean, default: false },
  // stack split bars (for counts)
  stacked: { type: Boolean, default: true },
  // a day / month breakdown includes the days / months without rows
  fill: { type: Boolean, default: false },
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  height: { type: Number, default: 0 },
  wide: { type: Boolean, default: false },
})
const router = useRouter()

const data = useDataset(props.dataset, 'breakdown', () => ({
  filters: props.filters,
  metric: props.metric,
  group_by: props.groupBy,
  split_by: props.splitBy || undefined,
  top: props.top,
  sort: props.sort,
  compare: props.compare ? 1 : 0,
  fill: props.fill ? 1 : 0,
}))

const format = (v) => formatter(data.data?.format)(v)
const groups = computed(() => data.data?.groups || [])
const series = computed(() => data.data?.series || [])
const cellOf = (g, s) => (data.data?.cells || []).find((c) => c.group === g.key && c.split === s.key)

const options = computed(() => {
  const categories = groups.value.map((g) => g.label)
  if (props.chart === 'donut') {
    return donutOptions({
      items: groups.value.map((g, i) => ({ name: g.label, value: g.value, color: colorFor(props.groupBy, g.key, i) })),
      format,
    })
  }
  if (props.chart === 'heatmap' && props.splitBy) {
    const cells = []
    groups.value.forEach((g, y) => series.value.forEach((s, x) => cells.push([x, y, cellOf(g, s)?.value ?? 0])))
    return heatmapOptions({ xs: series.value.map((s) => s.label), ys: categories, data: cells, format })
  }
  let chartSeries
  if (props.splitBy) {
    chartSeries = series.value.map((s, i) => ({
      name: s.label,
      values: groups.value.map((g) => cellOf(g, s)?.value ?? 0),
      color: colorFor(props.splitBy, s.key, i),
    }))
  } else {
    chartSeries = [
      {
        name: data.data?.metric_label || '',
        values: groups.value.map((g) => g.value),
        color: colorFor(props.groupBy, null, 0),
      },
    ]
    if (props.compare) {
      chartSeries.push({ name: __('Previous period'), values: groups.value.map((g) => g.previous ?? 0), color: MUTED })
    }
  }
  if (props.chart === 'line') return lineOptions({ categories, series: chartSeries, format })
  return barOptions({
    categories,
    series: chartSeries,
    horizontal: props.chart === 'hbar',
    stacked: Boolean(props.splitBy) && props.stacked,
    format,
  })
})

const chartHeight = computed(() => {
  if (props.height) return props.height
  if (['hbar', 'heatmap'].includes(props.chart)) return Math.max(220, groups.value.length * 28 + 80)
  return 280
})

function onSelect({ dataIndex, seriesIndex, data: point }) {
  if (props.chart === 'heatmap' && props.splitBy && Array.isArray(point?.value || point)) {
    const [x, y] = point.value || point
    const group = groups.value[y]
    return group && openDrill(cellOf(group, series.value[x])?.drill || group.drill, router)
  }
  const group = groups.value[dataIndex]
  if (!group) return
  if (props.splitBy && seriesIndex != null && props.chart !== 'donut') {
    return openDrill(cellOf(group, series.value[seriesIndex])?.drill || group.drill, router)
  }
  openDrill(group.drill, router)
}
</script>
