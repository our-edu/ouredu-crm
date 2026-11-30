<template>
  <div class="flex flex-col gap-4">
    <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <BreakdownCard
        dataset="marketing"
        :filters="filters"
        metric="leads"
        group-by="country"
        split-by="quality"
        :top="12"
        :title="__('Countries')"
        :subtitle="__('Leads by quality')"
      />
      <MetricTableCard
        dataset="marketing"
        :filters="filters"
        group-by="country"
        :metrics="['leads', 'mql_rate', 'avg_score']"
        share-of="leads"
        :heat="['leads']"
        :top="20"
        :wide="false"
        :title="__('Country Quality')"
      />
    </div>
    <div class="grid grid-cols-1 gap-4 lg:grid-cols-3">
      <BreakdownCard
        dataset="marketing"
        :filters="filters"
        metric="leads"
        group-by="platform"
        chart="donut"
        :height="240"
        :title="__('Platforms')"
      />
      <BreakdownCard
        dataset="marketing"
        :filters="filters"
        metric="mql_rate"
        group-by="platform"
        chart="vbar"
        :height="240"
        :title="__('MQL Rate by Platform')"
      />
      <BreakdownCard
        dataset="marketing"
        :filters="filters"
        metric="leads"
        group-by="organic"
        chart="donut"
        :height="240"
        :title="__('Paid vs Organic')"
      />
    </div>
    <BreakdownCard
      dataset="marketing"
      :filters="filters"
      metric="leads"
      group-by="weekday"
      split-by="hour"
      chart="heatmap"
      :top="0"
      :height="320"
      :title="__('When Leads Come In')"
      :subtitle="__('Leads per weekday and hour (server time)')"
      wide
    />
    <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <BreakdownCard
        dataset="marketing"
        :filters="filters"
        metric="leads"
        group-by="hour"
        split-by="quality"
        chart="vbar"
        :top="0"
        :title="__('Leads by Hour')"
      />
      <BreakdownCard
        dataset="marketing"
        :filters="filters"
        metric="leads"
        group-by="weekday"
        split-by="quality"
        chart="vbar"
        :top="0"
        :title="__('Leads by Weekday')"
      />
    </div>
  </div>
</template>
<script setup>
// Audience & Timing tab: where leads come from (countries, platforms, paid / organic)
// and when (weekday × hour).
import BreakdownCard from '@/components/Analytics/BreakdownCard.vue'
import MetricTableCard from '@/components/Analytics/MetricTableCard.vue'

defineProps({
  filters: { type: Object, required: true },
  compare: { type: Boolean, default: false },
})
</script>
