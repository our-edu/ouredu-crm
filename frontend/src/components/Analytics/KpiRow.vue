<template>
  <div class="grid grid-cols-2 gap-3 md:grid-cols-4" :class="columns">
    <KpiCard
      v-for="m in items"
      :key="m.key"
      :label="m.label"
      :value="data.data?.[m.key]?.value"
      :format="data.data?.[m.key]?.format || 'number'"
      :delta="compare ? data.data?.[m.key]?.delta : null"
      :inverse="m.inverse"
      :hint="m.hint"
      :clickable="Boolean(data.data?.[m.key]?.drill)"
      @click="openDrill(data.data[m.key].drill, router)"
    />
  </div>
</template>
<script setup>
// KPI cards of a dataset's metrics over the filtered rows (crm.api.analytics.kpis),
// with the change vs the previous period when comparing; a click opens the rows.
import KpiCard from './KpiCard.vue'
import { openDrill, useDataset } from './analytics'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  dataset: { type: String, required: true },
  filters: { type: Object, required: true },
  // [{key, label?, inverse?, hint?}] or metric keys
  metrics: { type: Array, required: true },
  compare: { type: Boolean, default: false },
  columns: { type: String, default: 'xl:grid-cols-8' },
})
const router = useRouter()

const keys = computed(() => props.metrics.map((m) => (typeof m === 'string' ? m : m.key)))
const data = useDataset(props.dataset, 'kpis', () => ({
  filters: props.filters,
  metrics: JSON.stringify(keys.value),
  compare: props.compare ? 1 : 0,
}))
const items = computed(() =>
  props.metrics.map((m) => {
    const item = typeof m === 'string' ? { key: m } : m
    return { ...item, label: item.label || data.data?.[item.key]?.label || '' }
  }),
)
</script>
