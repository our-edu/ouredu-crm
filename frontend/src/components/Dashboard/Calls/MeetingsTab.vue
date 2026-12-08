<template>
  <div class="flex flex-col gap-4">
    <div class="flex items-center gap-2 text-base text-ink-gray-5">
      <span>{{ __('Meetings by') }}</span>
      <FormControl
        v-model="meetingDate"
        type="select"
        class="w-48"
        :options="[{ label: __('Creation date'), value: 'Created' }, { label: __('Scheduled date'), value: 'Scheduled' }]"
      />
    </div>
    <SummaryCards :items="meetings.data?.summary" />
    <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <ChartCard
        :title="__('Completed Calls vs Meetings')"
        :report="meetings.data?.conversion_report"
        :loading="meetings.loading && !meetings.data"
        :empty="!conversion.length"
      >
        <CallsChart
          :options="barOptions({ categories: conversion.map((r) => r.agent), series: [{ name: __('Completed Calls'), values: conversion.map((r) => r.completed_calls), color: '#318AD8' }, { name: __('Meetings'), values: conversion.map((r) => r.meetings), color: '#48BB74' }], horizontal: true, format: fmtNumber })"
          :height="Math.max(260, conversion.length * 34 + 90)"
          @select="(e) => openDrill(conversion[e.dataIndex]?.report_drill, router)"
        />
      </ChartCard>
      <ChartCard
        :loading="meetings.loading && !meetings.data" :title="__('Conversion Ratio')" :subtitle="__('Meetings / completed calls')" :report="meetings.data?.conversion_report" :empty="!conversion.length">
        <CallsChart
          :options="barOptions({ categories: byRatio.map((r) => r.agent), series: [{ name: __('Conversion Ratio'), values: byRatio.map((r) => r.conversion_ratio), color: '#9C45E3' }], horizontal: true, format: fmtPercent })"
          :height="Math.max(260, conversion.length * 28 + 60)"
          @select="(e) => openDrill(byRatio[e.dataIndex]?.report_drill, router)"
        />
      </ChartCard>
      <ChartCard
        :loading="meetings.loading && !meetings.data" :title="__('Meeting Outcomes')" :report="meetings.data?.outcomes?.report" :empty="!outcomeTotals.length">
        <CallsChart
          :options="donutOptions({ items: outcomeTotals.map((o, i) => ({ name: o.label, value: o.value, color: PALETTE[i % PALETTE.length] })), format: fmtNumber })"
          :height="260"
          @select="openDrill(meetings.data?.outcomes?.report, router)"
        />
      </ChartCard>
      <ChartCard
        :loading="meetings.loading && !meetings.data" :title="__('Meeting Outcomes per Agent')" :report="meetings.data?.outcomes?.report" :empty="!outcomeRows.length">
        <CallsChart
          :options="barOptions({ categories: outcomeRows.map((r) => r.agent), series: outcomeKeys.map((o, i) => ({ name: o.label, values: outcomeRows.map((r) => r[o.key] || 0), color: PALETTE[i % PALETTE.length] })), horizontal: true, stacked: true, format: fmtNumber })"
          :height="Math.max(260, outcomeRows.length * 28 + 90)"
          @select="(e) => openDrill(outcomeRows[e.dataIndex]?.report_drill, router)"
        />
      </ChartCard>
    </div>
    <ChartCard
        :loading="meetings.loading && !meetings.data" :title="__('Table')" :empty="!conversion.length">
      <DataTable
        :columns="[
          { key: 'agent', label: __('Agent') },
          { key: 'completed_calls', label: __('Completed Calls'), format: 'number', align: 'right', heat: true },
          { key: 'meetings', label: __('Meetings'), format: 'number', align: 'right', heat: true },
          { key: 'conversion_ratio', label: __('Conversion Ratio'), format: 'percent', align: 'right' },
        ]"
        :rows="conversion"
        :drill="(row, col) => (col.key === 'meetings' ? row.meetings_drill : row.calls_drill)"
      />
    </ChartCard>
  </div>
</template>
<script setup>
// Meetings: "Connected Calls to Meetings" (conversion) and "Meetings Status"
// (outcomes). Meeting drill-downs open the Event list (no CRM portal list).
import CallsChart from '@/components/Analytics/AnalyticsChart.vue'
import ChartCard from '@/components/Analytics/ChartCard.vue'
import DataTable from '@/components/Analytics/DataTable.vue'
import SummaryCards from '@/components/Analytics/SummaryCards.vue'
import { PALETTE, fmtNumber, fmtPercent, openDrill, useCallsData } from './calls'
import { barOptions, donutOptions } from '@/components/Analytics/chartOptions'
import { FormControl } from 'frappe-ui'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({ filters: { type: Object, required: true }, compare: Boolean })
const router = useRouter()
const meetingDate = ref('Created')

const meetings = useCallsData('get_meetings', () => ({ filters: props.filters, meeting_date: meetingDate.value }))
const conversion = computed(() => meetings.data?.conversion || [])
const byRatio = computed(() => [...conversion.value].sort((a, b) => b.conversion_ratio - a.conversion_ratio))
const outcomeKeys = computed(() => meetings.data?.outcomes?.keys || [])
const outcomeRows = computed(() => meetings.data?.outcomes?.rows || [])
const outcomeTotals = computed(() => (meetings.data?.outcomes?.totals || []).filter((o) => o.value))
</script>
