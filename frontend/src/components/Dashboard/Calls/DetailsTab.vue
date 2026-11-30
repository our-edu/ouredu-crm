<template>
  <div class="flex flex-col gap-4">
    <SummaryCards :items="details.data?.summary" />
    <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <ChartCard
        :title="__('Most Called Organizations')"
        :subtitle="__('By status · click to open the calls')"
        :loading="details.loading && !details.data"
        :empty="!topOrganizations.length"
      >
        <CallsChart
          :options="barOptions({ categories: topOrganizations.map((o) => o.label), series: orgStatuses.map((s, i) => ({ name: __(s), values: topOrganizations.map((o) => o.statuses[s] || 0), color: colorFor('status', s, i) })), horizontal: true, stacked: true, format: fmtNumber })"
          :height="Math.max(260, topOrganizations.length * 28 + 90)"
          @select="(e) => openDrill(topOrganizations[e.dataIndex]?.drill, router)"
        />
      </ChartCard>
      <ChartCard
        :loading="details.loading && !details.data" :title="__('Calls and Organizations per Day')" :empty="!perDay.length">
        <CallsChart
          :options="lineOptions({ categories: perDay.map((d) => d.day), series: [{ name: __('Calls'), values: perDay.map((d) => d.calls), color: '#318AD8', area: true }, { name: __('Distinct Organizations'), values: perDay.map((d) => d.organizations), color: '#48BB74' }], format: fmtNumber })"
          :height="300"
          @select="(e) => openDrill(perDay[e.dataIndex]?.drill, router)"
        />
      </ChartCard>
      <ChartCard
        :loading="details.loading && !details.data" :title="__('Agent Activity')" :subtitle="__('Calls per agent per day')" :empty="!activity.cells?.length" wide>
        <CallsChart
          :options="heatmapOptions({ xs: activity.days, ys: activity.agents.map((a) => a.label), data: heatCells, format: fmtNumber })"
          :height="Math.max(240, activity.agents.length * 26 + 90)"
          @select="onHeatSelect"
        />
      </ChartCard>
      <ChartCard
        :loading="details.loading && !details.data" :title="__('Calls by Hour')" :subtitle="__('Completed vs other calls')" :empty="!hours.length">
        <CallsChart
          :options="barOptions({ categories: hours.map((h) => h.label), series: [{ name: __('Completed'), values: hours.map((h) => h.completed), color: '#48BB74' }, { name: __('Other'), values: hours.map((h) => h.calls - h.completed), color: '#C6CED6' }], stacked: true, format: fmtNumber })"
          :height="300"
          :clickable="false"
        />
      </ChartCard>
      <ChartCard
        :loading="details.loading && !details.data" :title="__('Latest Calls')" :subtitle="__('Click a row to open the call')" :empty="!latest.length">
        <DataTable
          :columns="[
            { key: 'creation', label: __('Time') },
            { key: 'agent_name', label: __('Agent') },
            { key: 'organization', label: __('Organization') },
            { key: 'status', label: __('Status') },
            { key: 'type', label: __('Type') },
          ]"
          :rows="latest"
          :drill="(row) => ({ doctype: 'CRM Call Log', filters: { name: row.call_log } })"
        />
      </ChartCard>
    </div>
  </div>
</template>
<script setup>
// Call details: "Calls vs Distinct Organizations" report summary plus organization,
// day, agent-activity and hour breakdowns, all aggregated on the server.
import CallsChart from '@/components/Analytics/AnalyticsChart.vue'
import ChartCard from '@/components/Analytics/ChartCard.vue'
import DataTable from '@/components/Analytics/DataTable.vue'
import SummaryCards from '@/components/Analytics/SummaryCards.vue'
import { colorFor, fmtNumber, openDrill, useCallsData } from './calls'
import { barOptions, heatmapOptions, lineOptions } from '@/components/Analytics/chartOptions'
import { formatDate } from '@/utils'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({ filters: { type: Object, required: true }, compare: Boolean })
const router = useRouter()

const details = useCallsData('get_call_details', () => ({ filters: props.filters, limit: 30 }))
const topOrganizations = computed(() => details.data?.top_organizations || [])
const orgStatuses = computed(() => {
  const set = new Set()
  topOrganizations.value.forEach((o) => Object.keys(o.statuses).forEach((s) => set.add(s)))
  const order = ['Completed', 'No Answer', 'Busy', 'Failed']
  return [...set].sort((a, b) => (order.indexOf(a) + 1 || 99) - (order.indexOf(b) + 1 || 99))
})
const perDay = computed(() => details.data?.per_day || [])
const activity = computed(() => details.data?.activity || { agents: [], days: [], cells: [] })
const heatCells = computed(() =>
  activity.value.cells.map((c) => [
    activity.value.days.indexOf(c.day),
    activity.value.agents.findIndex((a) => a.key === c.agent),
    c.calls,
  ]),
)
const hours = computed(() => details.data?.hours || [])
const latest = computed(() =>
  (details.data?.latest_calls || []).map((c) => ({ ...c, creation: formatDate(c.creation) })),
)

function onHeatSelect({ data }) {
  const [x, y] = data || []
  const day = activity.value.days[x]
  const agent = activity.value.agents[y]?.key
  openDrill(activity.value.cells.find((c) => c.day === day && c.agent === agent)?.drill, router)
}
</script>
