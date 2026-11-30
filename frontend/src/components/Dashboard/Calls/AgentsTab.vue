<template>
  <div class="flex flex-col gap-4">
    <SummaryCards :items="agents.data?.summary" />
    <ChartCard
      :title="__('Calls per Agent by Status')"
      :subtitle="__('From the Agent Calls report · click a bar to open the calls')"
      :loading="agents.loading && !agents.data"
      :empty="!rows.length"
    >
      <template #actions>
        <FormControl v-model="mode" type="select" class="w-32" :options="[{ label: __('Count'), value: 'count' }, { label: __('100%'), value: 'percent' }]" />
        <FormControl v-model="sortBy" type="select" class="w-40" :options="sortOptions" />
      </template>
      <CallsChart :options="chart" :height="Math.max(260, rows.length * 28 + 90)" @select="onSelect" />
    </ChartCard>
    <ChartCard
        :loading="agents.loading && !agents.data" :title="__('Performance Table')" :subtitle="__('Click a number to open the calls')" :empty="!rows.length">
      <DataTable :columns="columns" :rows="rows" :totals="totals" :drill="drill" />
    </ChartCard>
  </div>
</template>
<script setup>
import CallsChart from '@/components/Analytics/AnalyticsChart.vue'
import ChartCard from '@/components/Analytics/ChartCard.vue'
import DataTable from '@/components/Analytics/DataTable.vue'
import SummaryCards from '@/components/Analytics/SummaryCards.vue'
import { colorFor, fmtNumber, fmtPercent, openDrill, useCallsData } from './calls'
import { barOptions } from '@/components/Analytics/chartOptions'
import { FormControl } from 'frappe-ui'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({ filters: { type: Object, required: true }, compare: Boolean })
const router = useRouter()
const mode = ref('count')
const sortBy = ref('total')
const sortOptions = [
  { label: __('Sort by Total'), value: 'total' },
  { label: __('Sort by Completed'), value: 'completed' },
  { label: __('Sort by Answer Rate'), value: 'rate' },
]

const agents = useCallsData('get_agents', () => ({ filters: props.filters }))
const statuses = computed(() => agents.data?.statuses || [])
const rows = computed(() => {
  const data = (agents.data?.rows || []).map((r) => ({ ...r, rate: r.total ? (100 * (r.completed || 0)) / r.total : 0 }))
  return data.sort((a, b) => (b[sortBy.value] || 0) - (a[sortBy.value] || 0))
})

const chart = computed(() =>
  barOptions({
    categories: rows.value.map((r) => r.agent),
    series: statuses.value.map((s, i) => ({
      name: s.label,
      color: colorFor('status', statusValue(s), i),
      values: rows.value.map((r) =>
        mode.value === 'percent' ? (r.total ? Math.round((1000 * (r[s.key] || 0)) / r.total) / 10 : 0) : r[s.key] || 0,
      ),
    })),
    horizontal: true,
    stacked: true,
    format: mode.value === 'percent' ? fmtPercent : fmtNumber,
  }),
)

// status column fieldname -> status value, for colours (labels may be translated)
const statusValue = (s) =>
  ({ completed: 'Completed', no_answer: 'No Answer', busy: 'Busy', failed: 'Failed', in_progress: 'In Progress', initiated: 'Initiated', ringing: 'Ringing', queued: 'Queued', canceled: 'Canceled', wrong_number: 'Wrong Number' })[s.key] || s.label

function onSelect({ dataIndex, seriesIndex }) {
  const row = rows.value[dataIndex]
  const status = statuses.value[seriesIndex]
  if (row) openDrill((status && row.status_drills[status.key]) || row.drill, router)
}

const columns = computed(() => [
  { key: 'agent', label: __('Agent') },
  ...statuses.value.map((s) => ({ key: s.key, label: s.label, format: 'number', align: 'right', heat: true })),
  { key: 'total', label: __('Total'), format: 'number', align: 'right' },
  { key: 'rate', label: __('Answer Rate'), format: 'percent', align: 'right' },
])
const totals = computed(() => {
  const t = { total: 0 }
  for (const s of statuses.value) t[s.key] = 0
  for (const r of rows.value) {
    t.total += r.total
    for (const s of statuses.value) t[s.key] += r[s.key] || 0
  }
  t.rate = t.total ? (100 * (t.completed || 0)) / t.total : 0
  return t
})
function drill(row, col) {
  if (col.key === 'agent' || col.key === 'total') return row.drill
  return row.status_drills?.[col.key] || null
}
</script>
