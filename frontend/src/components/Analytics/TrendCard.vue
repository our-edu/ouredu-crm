<template>
  <ChartCard
    :title="title"
    :subtitle="subtitle || byLabel"
    :loading="data.loading && !data.data"
    :empty="data.data && !data.data.points.some((p) => keys.some((k) => p[k]))"
    :wide="wide"
  >
    <template #actions><slot name="actions" /></template>
    <AnalyticsChart :options="options" :height="height" @select="onSelect" />
  </ChartCard>
</template>
<script setup>
// A dataset's metrics over time (crm.api.analytics.trend): per hour for one day,
// per month for long / open periods, else per day. A click opens that period's rows.
import AnalyticsChart from './AnalyticsChart.vue'
import ChartCard from './ChartCard.vue'
import { PALETTE, formatter, openDrill, useDataset } from './analytics'
import { barOptions, lineOptions } from './chartOptions'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  dataset: { type: String, required: true },
  filters: { type: Object, required: true },
  // metric keys, or [{key, color?, area?}]
  metrics: { type: Array, required: true },
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  // hour | day | month (default: chosen from the period)
  by: { type: String, default: '' },
  chart: { type: String, default: 'line' },
  height: { type: Number, default: 280 },
  wide: { type: Boolean, default: false },
})
const router = useRouter()

const items = computed(() => props.metrics.map((m) => (typeof m === 'string' ? { key: m } : m)))
const keys = computed(() => items.value.map((m) => m.key))
const data = useDataset(props.dataset, 'trend', () => ({
  filters: props.filters,
  metrics: JSON.stringify(keys.value),
  by: props.by || undefined,
}))

const byLabel = computed(
  () => ({ hour: __('Per hour'), day: __('Per day'), month: __('Per month') })[data.data?.by] || '',
)
const options = computed(() => {
  const points = data.data?.points || []
  const meta = Object.fromEntries((data.data?.metrics || []).map((m) => [m.key, m]))
  const format = formatter(meta[keys.value[0]]?.format)
  const series = items.value.map((m, i) => ({
    name: meta[m.key]?.label || m.key,
    values: points.map((p) => p[m.key]),
    color: m.color || PALETTE[i % PALETTE.length],
    area: m.area ?? i === 0,
  }))
  const categories = points.map((p) => p.label)
  return props.chart === 'bar'
    ? barOptions({ categories, series, format })
    : lineOptions({ categories, series, format })
})

function onSelect({ dataIndex }) {
  openDrill(data.data?.points?.[dataIndex]?.drill, router)
}
</script>
