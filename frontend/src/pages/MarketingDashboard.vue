<template>
  <div class="flex h-full flex-col overflow-hidden">
    <LayoutHeader>
      <template #left-header>
        <Breadcrumbs :items="[{ label: __('Marketing Dashboard'), route: { name: 'Marketing Dashboard' } }]" />
      </template>
      <template #right-header>
        <Button :label="__('Refresh')" :iconLeft="LucideRefreshCcw" @click="reloadKey++" />
      </template>
    </LayoutHeader>
    <div class="flex-1 overflow-y-auto">
      <div class="flex flex-col gap-4 p-5 pb-8">
        <MarketingFilters v-model="filters" v-model:compare="compare" />

        <div class="flex flex-wrap gap-1 border-b">
          <button
            v-for="t in tabs"
            :key="t.key"
            class="-mb-px border-b-2 px-3 py-2 text-base"
            :class="
              tab === t.key
                ? 'border-ink-gray-9 font-medium text-ink-gray-9'
                : 'border-transparent text-ink-gray-5 hover:text-ink-gray-8'
            "
            @click="tab = t.key"
          >
            {{ t.label }}
          </button>
        </div>

        <component
          :is="tabs.find((t) => t.key === tab).component"
          :key="`${tab}-${reloadKey}`"
          :filters="apiFilters"
          :compare="compare"
        />
      </div>
    </div>
  </div>
</template>
<script setup>
// Marketing Workflow → Dashboard: analytics of the lead ads (volume, quality,
// campaigns, forms and their answers, audience, timing, data health) with rich
// filters. Data: the "marketing" dataset of the CRM analytics engine
// (fcrm_meta_integration marketing_analytics.py) and marketing_dashboard.py.
import LucideRefreshCcw from '~icons/lucide/refresh-ccw'
import LayoutHeader from '@/components/LayoutHeader.vue'
import { periodDates } from '@/components/Analytics/PeriodPicker.vue'
import MarketingFilters, { emptyFilters } from '@/components/Marketing/Dashboard/MarketingFilters.vue'
import OverviewTab from '@/components/Marketing/Dashboard/OverviewTab.vue'
import CampaignsTab from '@/components/Marketing/Dashboard/CampaignsTab.vue'
import FormsTab from '@/components/Marketing/Dashboard/FormsTab.vue'
import AudienceTab from '@/components/Marketing/Dashboard/AudienceTab.vue'
import HealthTab from '@/components/Marketing/Dashboard/HealthTab.vue'
import { getSettings } from '@/stores/settings'
import { Breadcrumbs, usePageMeta } from 'frappe-ui'
import { useStorage } from '@vueuse/core'
import { computed, provide, ref } from 'vue'

const { brand } = getSettings()
usePageMeta(() => ({ title: __('Marketing Dashboard'), icon: brand.favicon }))
provide('analyticsEmptyText', __('No leads for these filters'))

const tabs = [
  { key: 'overview', label: __('Overview'), component: OverviewTab },
  { key: 'campaigns', label: __('Campaigns'), component: CampaignsTab },
  { key: 'forms', label: __('Forms & Quality'), component: FormsTab },
  { key: 'audience', label: __('Audience & Timing'), component: AudienceTab },
  { key: 'health', label: __('Data Health'), component: HealthTab },
]
const tab = useStorage('marketingDashboardTab', 'overview')
if (!tabs.some((t) => t.key === tab.value)) tab.value = 'overview'

// the filters are remembered per browser (new filter keys get their defaults)
const filters = useStorage('marketingDashboardFilters', emptyFilters(), undefined, { mergeDefaults: true })
const compare = ref(false)
const reloadKey = ref(0)

// what the API gets: the period's dates and the chosen values only
const apiFilters = computed(() => {
  const f = filters.value
  const out = { ...periodDates(f.period) }
  for (const key of ['channel', 'ad_account', 'page', 'campaign', 'adset', 'ad', 'form', 'platform', 'country', 'quality', 'template']) {
    if (f[key]?.length) out[key] = f[key]
  }
  if (f.organic && f.organic !== 'all') out.organic = f.organic
  const set = (v) => v !== '' && v != null
  if (set(f.score_min) || set(f.score_max)) out.score = [f.score_min ?? '', f.score_max ?? '']
  return out
})
</script>
