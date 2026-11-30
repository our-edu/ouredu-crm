<template>
  <div class="flex flex-col gap-4">
    <div class="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
      <KpiCard
        v-for="kpi in kpis"
        :key="kpi.key"
        :label="kpi.label"
        :value="kpi.value"
        :format="kpi.format"
        :delta="compare ? kpi.delta : null"
        :inverse="kpi.inverse"
        :hint="kpi.hint"
        :clickable="Boolean(kpi.drill)"
        @click="openDrill(kpi.drill, router)"
      />
    </div>

    <ExplorerCard
      dataset="calls"
      storage-key="callsDashboardExplorer"
      :defaults="{ metric: 'calls', group_by: 'agent' }"
      :filters="filters"
      :compare="compare"
      :wide="false"
    />

    <div class="grid grid-cols-1 gap-4 lg:grid-cols-3">
      <ChartCard :title="__('Calls by Status')" :loading="overview.loading && !overview.data" :empty="!overview.data?.statuses?.length">
        <CallsChart
          :options="donutOptions({ items: statusItems, format: fmtNumber })"
          :height="260"
          @select="(e) => openDrill(overview.data.statuses[e.dataIndex]?.drill, router)"
        />
      </ChartCard>
      <ChartCard :title="__('Outgoing / Incoming')" :loading="overview.loading && !overview.data" :empty="!overview.data?.types?.length">
        <CallsChart
          :options="donutOptions({ items: typeItems, format: fmtNumber })"
          :height="260"
          @select="(e) => openDrill(overview.data.types[e.dataIndex]?.drill, router)"
        />
      </ChartCard>
      <ChartCard
        :title="overview.data?.trend?.by === 'hour' ? __('Calls by Hour') : __('Daily Trend')"
        :subtitle="__('Completed vs all calls')"
        :loading="overview.loading && !overview.data"
        :empty="!overview.data?.trend?.points?.length"
      >
        <CallsChart
          :options="trendOptions"
          :height="260"
          :clickable="overview.data?.trend?.by === 'day'"
          @select="(e) => openDrill(overview.data.trend.points[e.dataIndex]?.drill, router)"
        />
      </ChartCard>
    </div>
  </div>
</template>
<script setup>
import CallsChart from '@/components/Analytics/AnalyticsChart.vue'
import ChartCard from '@/components/Analytics/ChartCard.vue'
import ExplorerCard from '@/components/Analytics/ExplorerCard.vue'
import KpiCard from '@/components/Analytics/KpiCard.vue'
import { colorFor, fmtNumber, openDrill, useCallsData } from './calls'
import { donutOptions, lineOptions } from '@/components/Analytics/chartOptions'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  filters: { type: Object, required: true },
  compare: { type: Boolean, default: false },
})
const router = useRouter()

const overview = useCallsData('get_overview', () => ({ filters: props.filters, compare: props.compare ? 1 : 0 }))

const KPI_META = {
  calls: { label: __('Total Calls') },
  completed: { label: __('Completed Calls') },
  answer_rate: { label: __('Answer Rate'), format: 'percent' },
  no_answer: { label: __('No Answer'), inverse: true },
  organizations: { label: __('Distinct Organizations') },
  agents: { label: __('Active Agents') },
  calls_per_agent: { label: __('Calls per Agent') },
  avg_talk_time: { label: __('Avg. Talk Time'), format: 'duration', hint: __('answered calls') },
  meetings: { label: __('Meetings') },
  conversion_ratio: { label: __('Calls → Meetings'), format: 'percent', hint: __('meetings / completed calls') },
}

const kpis = computed(() =>
  (overview.data?.kpis || []).map((k) => ({ ...k, format: 'number', ...KPI_META[k.key] })),
)

const statusItems = computed(() =>
  (overview.data?.statuses || []).map((s) => ({ name: s.label, value: s.value, color: colorFor('status', s.key) })),
)
const typeItems = computed(() =>
  (overview.data?.types || []).map((t, i) => ({ name: t.label, value: t.value, color: colorFor('type', t.key, i) })),
)

const trendOptions = computed(() => {
  const points = overview.data?.trend?.points || []
  return lineOptions({
    categories: points.map((p) => p.label),
    series: [
      { name: __('All Calls'), values: points.map((p) => p.calls), color: '#318AD8', area: true },
      { name: __('Completed'), values: points.map((p) => p.completed), color: '#48BB74' },
    ],
    format: fmtNumber,
  })
})
</script>
