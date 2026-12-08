<template>
  <div class="flex flex-col gap-4">
    <div class="flex flex-wrap items-center gap-2 text-base text-ink-gray-5">
      <span>{{ __('Status') }}</span>
      <FormControl v-model="status" type="select" class="w-40" :options="statusOptions" />
      <span>· {{ typeLabel }}</span>
    </div>
    <SummaryCards :items="organizations.data?.summary" />
    <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <ChartCard
        :title="__('Calls vs Organizations per Agent')"
        :report="organizations.data?.report"
        :loading="organizations.loading && !organizations.data"
        :empty="!rows.length"
      >
        <CallsChart
          :options="barOptions({ categories: rows.map((r) => r.agent), series: [{ name: __('Calls'), values: rows.map((r) => r.calls), color: '#318AD8' }, { name: __('Organizations'), values: rows.map((r) => r.organizations), color: '#48BB74' }], horizontal: true, format: fmtNumber })"
          :height="Math.max(260, rows.length * 34 + 90)"
          @select="(e) => openDrill(rows[e.dataIndex]?.report_drill, router)"
        />
      </ChartCard>
      <ChartCard
        :loading="organizations.loading && !organizations.data"
        :title="__('Coverage')"
        :subtitle="__('Distinct organizations / calls: higher = reaching more organizations')"
        :report="organizations.data?.report"
        :empty="!rows.length"
      >
        <CallsChart
          :options="barOptions({ categories: coverage.map((r) => r.agent), series: [{ name: __('Coverage'), values: coverage.map((r) => r.coverage), color: '#2EC4B6' }], horizontal: true, format: fmtPercent })"
          :height="Math.max(260, rows.length * 28 + 60)"
          @select="(e) => openDrill(coverage[e.dataIndex]?.report_drill, router)"
        />
      </ChartCard>
    </div>
    <ChartCard
      :title="__('Calls vs Distinct Organizations')"
      :subtitle="__('Click a bar to open the report')"
      :report="organizations.data?.distinct?.report"
      :loading="organizations.loading && !organizations.data"
      :empty="!distinctTotals.length"
    >
      <CallsChart
        :options="barOptions({ categories: distinctTotals.map((t) => t.label), series: [{ name: __('Count'), values: distinctTotals.map((t) => t.value), color: '#318AD8' }], horizontal: true, format: fmtNumber })"
        :height="Math.max(220, distinctTotals.length * 34 + 60)"
        @select="openDrill(organizations.data?.distinct?.report, router)"
      />
    </ChartCard>
    <ChartCard
        :loading="organizations.loading && !organizations.data" :title="__('Table')" :empty="!rows.length">
      <DataTable
        :columns="[
          { key: 'agent', label: __('Agent') },
          { key: 'calls', label: __('Calls'), format: 'number', align: 'right', heat: true },
          { key: 'organizations', label: __('Organizations'), format: 'number', align: 'right', heat: true },
          { key: 'coverage', label: __('Coverage'), format: 'percent', align: 'right' },
        ]"
        :rows="rows"
        :drill="(row) => row.drill"
      />
    </ChartCard>
  </div>
</template>
<script setup>
// "Calls vs Organizations Count" report (per agent) and the totals of the "Calls vs
// Distinct Organizations" report. The call Type comes from the dashboard's
// filter (Both / Outgoing / Incoming); the status is chosen here (Completed by
// default, like the report).
import CallsChart from '@/components/Analytics/AnalyticsChart.vue'
import ChartCard from '@/components/Analytics/ChartCard.vue'
import DataTable from '@/components/Analytics/DataTable.vue'
import SummaryCards from '@/components/Analytics/SummaryCards.vue'
import { fmtNumber, fmtPercent, openDrill, useCallsData } from './calls'
import { barOptions } from '@/components/Analytics/chartOptions'
import { FormControl, createResource } from 'frappe-ui'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({ filters: { type: Object, required: true }, compare: Boolean })
const router = useRouter()
// "all" = no status filter (select options can't have an empty value)
const status = ref(props.filters.status || 'Completed')

const filterOptions = createResource({
  url: 'ouredu_fcrm_customizations.api.calls_dashboard.get_filter_options',
  cache: 'callsDashboardFilterOptions',
  auto: true,
})
const statusOptions = computed(() => [
  { label: __('All Statuses'), value: 'all' },
  ...(filterOptions.data?.statuses || []).map((s) => ({ label: __(s), value: s })),
])
const typeLabel = computed(() =>
  props.filters.type && props.filters.type !== 'Both' ? __('{0} calls', [__(props.filters.type)]) : __('Outgoing and incoming calls'),
)

const organizations = useCallsData('get_organizations', () => ({
  filters: { ...props.filters, status: status.value !== 'all' ? status.value : undefined },
}))
const rows = computed(() => organizations.data?.rows || [])
// totals of the "Calls vs Distinct Organizations" report, with the same filters
const distinctTotals = computed(() => organizations.data?.distinct?.totals || [])
const coverage = computed(() => [...rows.value].sort((a, b) => b.coverage - a.coverage))
</script>
