<template>
  <div class="flex flex-col gap-4">
    <!-- where we are in campaign → ad set → ad -->
    <div class="flex flex-wrap items-center gap-1 text-base">
      <template v-for="(crumb, i) in crumbs" :key="i">
        <span v-if="i" class="text-ink-gray-4">/</span>
        <button
          class="rounded px-1.5 py-0.5"
          :class="i === crumbs.length - 1 ? 'font-medium text-ink-gray-9' : 'text-ink-gray-5 hover:bg-surface-gray-2'"
          @click="goTo(i)"
        >
          {{ crumb.label }}
        </button>
      </template>
      <span class="ml-2 text-sm text-ink-gray-5">
        {{ level.key !== 'ad' ? __('Click a name to see its {0}', [level.childLabel]) : '' }}
      </span>
    </div>

    <MetricTableCard
      :key="level.key + scopeKey"
      dataset="marketing"
      :filters="scopedFilters"
      :group-by="level.key"
      :metrics="['leads', 'evaluated', 'mql', 'mql_rate', 'avg_score', 'evaluated_rate', 'forms', 'countries']"
      share-of="leads"
      :heat="['leads', 'mql_rate']"
      :openable="level.key !== 'ad'"
      :title="level.title"
      :subtitle="__('Sorted by leads')"
      @open="open"
    />

    <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <BreakdownCard
        dataset="marketing"
        :filters="scopedFilters"
        metric="leads"
        :group-by="level.key"
        split-by="quality"
        :top="12"
        :title="__('Leads by Quality')"
        :subtitle="level.title"
      />
      <BreakdownCard
        dataset="marketing"
        :filters="scopedFilters"
        metric="mql_rate"
        :group-by="level.key"
        :top="12"
        :title="__('MQL Rate')"
        :subtitle="__('MQL / evaluated leads, of {0}', [level.title.toLowerCase()])"
      />
    </div>
    <BreakdownCard
      dataset="marketing"
      :filters="scopedFilters"
      metric="leads"
      :group-by="timeDimension"
      :split-by="level.key"
      chart="line"
      :stacked="false"
      :top="0"
      fill
      :title="__('Leads over Time by {0}', [level.label])"
      wide
    />
  </div>
</template>
<script setup>
// Campaigns tab: campaign → ad set → ad performance. A name drills into its
// children here; numbers open the leads behind them.
import BreakdownCard from '@/components/Analytics/BreakdownCard.vue'
import MetricTableCard from '@/components/Analytics/MetricTableCard.vue'
import { computed, ref } from 'vue'

const props = defineProps({
  filters: { type: Object, required: true },
  compare: { type: Boolean, default: false },
})

const LEVELS = [
  { key: 'campaign', label: __('Campaign'), title: __('Campaigns'), childLabel: __('ad sets') },
  { key: 'adset', label: __('Ad Set'), title: __('Ad Sets'), childLabel: __('ads') },
  { key: 'ad', label: __('Ad'), title: __('Ads'), childLabel: '' },
]
// the opened campaign / ad set: [{key, label}]
const path = ref([])
const level = computed(() => LEVELS[path.value.length])

const scopedFilters = computed(() => {
  const scoped = { ...props.filters }
  path.value.forEach((p, i) => (scoped[LEVELS[i].key] = [p.key]))
  return scoped
})
const scopeKey = computed(() => path.value.map((p) => p.key).join('/'))

const crumbs = computed(() => [
  { label: __('All Campaigns') },
  ...path.value.map((p, i) => ({ label: `${LEVELS[i].label}: ${p.label}` })),
])

function open(row) {
  if (path.value.length < LEVELS.length - 1) path.value = [...path.value, { key: row.key, label: row.label }]
}
function goTo(i) {
  path.value = path.value.slice(0, i)
}

// per day for up to ~3 months, else per month
const timeDimension = computed(() => {
  const { from_date, to_date } = props.filters
  if (!from_date) return 'month'
  return (new Date(to_date) - new Date(from_date)) / 86400000 > 92 ? 'month' : 'day'
})
</script>
