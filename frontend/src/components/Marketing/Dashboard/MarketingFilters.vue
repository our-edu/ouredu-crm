<template>
  <div class="flex flex-col gap-2">
    <div class="flex flex-wrap items-center gap-2">
      <PeriodPicker v-model="model.period" />
      <div v-for="f in mainFilters" :key="f.key" class="w-44">
        <MultiSelect
          v-model="model[f.key]"
          :options="optionsOf(f.key)"
          :placeholder="f.label"
          :loading="options.loading"
        />
      </div>
      <Button
        :label="showMore ? __('Fewer filters') : __('More filters')"
        variant="ghost"
        @click="showMore = !showMore"
      >
        <template #suffix>
          <Badge v-if="!showMore && moreCount" :label="String(moreCount)" theme="blue" />
        </template>
      </Button>
      <Switch v-model="compare" :label="__('Compare with previous period')" class="!w-auto" />
      <Button v-if="activeCount" variant="ghost" :label="__('Clear filters ({0})', [activeCount])" @click="clear" />
    </div>
    <div v-if="showMore" class="flex flex-wrap items-center gap-2">
      <div v-for="f in moreFilters" :key="f.key" class="w-44">
        <MultiSelect
          v-model="model[f.key]"
          :options="optionsOf(f.key)"
          :placeholder="f.label"
          :loading="options.loading"
        />
      </div>
      <FormControl
        v-model="model.organic"
        type="select"
        class="w-36"
        :options="[
          { label: __('Paid & Organic'), value: 'all' },
          { label: __('Paid'), value: '0' },
          { label: __('Organic'), value: '1' },
        ]"
      />
      <div class="flex items-center gap-1">
        <FormControl v-model="model.score_min" type="number" class="w-28" :placeholder="__('Min score %')" />
        <span class="text-ink-gray-5">–</span>
        <FormControl v-model="model.score_max" type="number" class="w-28" :placeholder="__('Max score %')" />
      </div>
    </div>
  </div>
</template>
<script setup>
// Filters of the Marketing dashboard: period, channel, ads hierarchy (ad account → campaign →
// ad set → ad, page → form; child options narrow to the chosen parents), and the
// leads' platform / country / quality / template / source / score.
import PeriodPicker from '@/components/Analytics/PeriodPicker.vue'
import { Badge, FormControl, MultiSelect, Switch, createResource } from 'frappe-ui'
import { computed, ref, watch } from 'vue'

const model = defineModel({ type: Object, required: true })
const compare = defineModel('compare', { type: Boolean, default: false })

const options = createResource({
  url: 'fcrm_meta_integration.fcrm_meta_integration.marketing_dashboard.get_filter_options',
  cache: 'marketingDashboardFilterOptions',
  auto: true,
})

const mainFilters = [
  { key: 'channel', label: __('Channels'), options: 'channels' },
  { key: 'ad_account', label: __('Ad Accounts'), options: 'ad_accounts' },
  { key: 'campaign', label: __('Campaigns'), options: 'campaigns', parent: 'ad_account' },
  { key: 'adset', label: __('Ad Sets'), options: 'adsets', parent: 'campaign' },
  { key: 'ad', label: __('Ads'), options: 'ads', parent: 'adset' },
  { key: 'page', label: __('Pages'), options: 'pages' },
  { key: 'form', label: __('Lead Forms'), options: 'forms', parent: 'page' },
]
const moreFilters = [
  { key: 'platform', label: __('Platforms'), options: 'platforms' },
  { key: 'country', label: __('Countries'), options: 'countries' },
  { key: 'quality', label: __('Quality'), options: 'qualities' },
  { key: 'template', label: __('Templates'), options: 'templates' },
]
const allFilters = [...mainFilters, ...moreFilters]
const showMore = ref(false)

// the options of a filter, narrowed to the chosen parents (campaigns of the chosen
// ad accounts ...)
function optionsOf(key) {
  const f = allFilters.find((x) => x.key === key)
  let list = options.data?.[f.options] || []
  const parents = f.parent ? model.value[f.parent] || [] : []
  if (parents.length) list = list.filter((o) => parents.includes(o.parent))
  return list.map((o) => ({ label: o.count ? `${o.label} (${o.count})` : o.label, value: o.value }))
}

// drop chosen children that no longer belong to the chosen parents
watch(
  () => mainFilters.map((f) => (model.value[f.key] || []).join(',')).join('|'),
  () => {
    for (const f of mainFilters.filter((x) => x.parent)) {
      const allowed = new Set(optionsOf(f.key).map((o) => o.value))
      const kept = (model.value[f.key] || []).filter((v) => allowed.has(v))
      if (kept.length !== (model.value[f.key] || []).length) model.value[f.key] = kept
    }
  },
)

const moreCount = computed(
  () =>
    moreFilters.filter((f) => model.value[f.key]?.length).length +
    (model.value.organic !== 'all' ? 1 : 0) +
    ([model.value.score_min, model.value.score_max].some((v) => v !== '' && v != null) ? 1 : 0),
)
const activeCount = computed(() => mainFilters.filter((f) => model.value[f.key]?.length).length + moreCount.value)

function clear() {
  model.value = { ...emptyFilters(), period: model.value.period }
}
</script>
<script>
export function emptyFilters() {
  return {
    period: { preset: 'last_90', range: '' },
    channel: [],
    ad_account: [],
    page: [],
    campaign: [],
    adset: [],
    ad: [],
    form: [],
    platform: [],
    country: [],
    quality: [],
    template: [],
    organic: 'all',
    score_min: '',
    score_max: '',
  }
}
</script>
