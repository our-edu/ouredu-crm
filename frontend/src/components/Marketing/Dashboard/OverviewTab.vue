<template>
  <div class="flex flex-col gap-4">
    <KpiRow
      dataset="marketing"
      :filters="filters"
      :compare="compare"
      :metrics="[
        'leads',
        'evaluated',
        'mql',
        { key: 'mql_rate', hint: __('MQL / evaluated leads') },
        { key: 'avg_score', hint: __('Of the evaluated leads') },
        'campaigns',
        'forms',
        'countries',
      ]"
    />
    <TrendCard
      dataset="marketing"
      :filters="filters"
      :title="__('Leads over Time')"
      :metrics="[
        { key: 'leads', color: '#318AD8' },
        { key: 'evaluated', color: '#F6A609', area: false },
        { key: 'mql', color: '#48BB74', area: false },
      ]"
      :height="300"
    />
    <div class="grid grid-cols-1 gap-4 lg:grid-cols-3">
      <BreakdownCard
        dataset="marketing"
        :filters="filters"
        metric="leads"
        group-by="quality"
        chart="donut"
        :height="260"
        :title="__('Lead Quality')"
        :subtitle="__('MQL / not MQL / not evaluated')"
      />
      <BreakdownCard
        dataset="marketing"
        :filters="filters"
        metric="leads"
        group-by="platform"
        chart="donut"
        :height="260"
        :title="__('Platforms')"
      />
      <BreakdownCard
        dataset="marketing"
        :filters="filters"
        metric="leads"
        group-by="country"
        chart="hbar"
        :top="8"
        :title="__('Top Countries')"
      />
    </div>
    <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <BreakdownCard
        dataset="marketing"
        :filters="filters"
        metric="leads"
        group-by="campaign"
        split-by="quality"
        chart="hbar"
        :top="10"
        :title="__('Top Campaigns')"
        :subtitle="__('Leads by quality')"
      />
      <BreakdownCard
        dataset="marketing"
        :filters="filters"
        metric="leads"
        group-by="form"
        split-by="quality"
        chart="hbar"
        :top="10"
        :title="__('Top Lead Forms')"
        :subtitle="__('Leads by quality')"
      />
    </div>
    <ExplorerCard
      dataset="marketing"
      storage-key="marketingDashboardExplorer"
      :defaults="{ metric: 'leads', group_by: 'campaign', split_by: 'quality' }"
      :filters="filters"
      :compare="compare"
    />
  </div>
</template>
<script setup>
import BreakdownCard from '@/components/Analytics/BreakdownCard.vue'
import ExplorerCard from '@/components/Analytics/ExplorerCard.vue'
import KpiRow from '@/components/Analytics/KpiRow.vue'
import TrendCard from '@/components/Analytics/TrendCard.vue'

defineProps({
  filters: { type: Object, required: true },
  compare: { type: Boolean, default: false },
})
</script>
