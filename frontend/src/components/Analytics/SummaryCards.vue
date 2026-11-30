<template>
  <div v-if="items?.length" class="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
    <KpiCard
      v-for="item in items"
      :key="item.label"
      :label="item.label"
      :value="item.value"
      :format="formats[item.datatype] || 'number'"
    />
  </div>
</template>
<script setup>
// The `report_summary` cards of a script report
import KpiCard from './KpiCard.vue'

defineProps({ items: { type: Array, default: () => [] } })
const formats = { Percent: 'percent', Duration: 'duration', Int: 'number', Float: 'number' }
</script>
