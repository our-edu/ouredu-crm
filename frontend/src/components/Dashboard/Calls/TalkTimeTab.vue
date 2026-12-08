<template>
  <div class="flex flex-col gap-4">
    <SummaryCards :items="talk.data?.summary" />
    <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <ChartCard
        :title="__('Call Duration per Agent')"
        :subtitle="__('Answered calls by duration')"
        :report="talk.data?.report"
        :loading="talk.loading && !talk.data"
        :empty="!rows.length"
      >
        <CallsChart
          :options="barOptions({ categories: rows.map((r) => r.agent), series: buckets.map((b, i) => ({ name: b.label, values: rows.map((r) => r[b.key] || 0), color: ['#F6A609', '#86B6EF', '#318AD8', '#1C4E80'][i] })), horizontal: true, stacked: true, format: fmtNumber })"
          :height="Math.max(260, rows.length * 28 + 90)"
          @select="(e) => openDrill(rows[e.dataIndex]?.report_drill, router)"
        />
      </ChartCard>
      <ChartCard
        :loading="talk.loading && !talk.data" :title="__('Average Talk Time')" :subtitle="__('Per answered call')" :report="talk.data?.report" :empty="!rows.length">
        <CallsChart
          :options="barOptions({ categories: byAverage.map((r) => r.agent), series: [{ name: __('Avg. Talk Time'), values: byAverage.map((r) => r.avg_talk_time), color: '#48BB74' }], horizontal: true, format: fmtDuration })"
          :height="Math.max(260, rows.length * 28 + 60)"
          @select="(e) => openDrill(byAverage[e.dataIndex]?.report_drill, router)"
        />
      </ChartCard>
    </div>
    <ChartCard
        :loading="talk.loading && !talk.data" :title="__('Table')" :empty="!rows.length">
      <DataTable
        :columns="[
          { key: 'agent', label: __('Agent') },
          { key: 'answered_calls', label: __('Answered Calls'), format: 'number', align: 'right', heat: true },
          { key: 'total_talk_time', label: __('Total Talk Time'), format: 'duration', align: 'right', heat: true },
          { key: 'avg_talk_time', label: __('Avg. Talk Time'), format: 'duration', align: 'right' },
          ...buckets.map((b) => ({ key: b.key, label: b.label, format: 'number', align: 'right' })),
        ]"
        :rows="rows"
        :drill="(row) => row.drill"
      />
    </ChartCard>
  </div>
</template>
<script setup>
// Call quality: talk time of answered calls ("Call Talk Time" report)
import CallsChart from '@/components/Analytics/AnalyticsChart.vue'
import ChartCard from '@/components/Analytics/ChartCard.vue'
import DataTable from '@/components/Analytics/DataTable.vue'
import SummaryCards from '@/components/Analytics/SummaryCards.vue'
import { fmtDuration, fmtNumber, openDrill, useCallsData } from './calls'
import { barOptions } from '@/components/Analytics/chartOptions'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({ filters: { type: Object, required: true }, compare: Boolean })
const router = useRouter()

const talk = useCallsData('get_talk_time', () => ({ filters: props.filters }))
const rows = computed(() => talk.data?.rows || [])
const buckets = computed(() => (talk.data?.buckets || []).filter((b) => b.key !== 'total_talk_time' && b.key !== 'avg_talk_time'))
const byAverage = computed(() => [...rows.value].sort((a, b) => b.avg_talk_time - a.avg_talk_time))
</script>
