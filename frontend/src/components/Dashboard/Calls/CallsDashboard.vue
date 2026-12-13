<template>
  <div class="flex flex-col gap-4 px-5 pb-8">
    <!-- filters (the period comes from the dashboard page) -->
    <div class="flex flex-wrap items-end gap-3">
      <FormControl
        v-model="filters.agent"
        class="w-48"
        type="select"
        :options="[{ label: __('All Agents'), value: ALL }, ...(options.data?.agents || [])]"
      />
      <FormControl
        v-model="filters.type"
        class="w-36"
        type="select"
        :options="(options.data?.types || ['Both']).map((t) => ({ label: t === 'Both' ? __('All Types') : __(t), value: t }))"
      />
      <FormControl
        v-model="filters.status"
        class="w-40"
        type="select"
        :options="[{ label: __('All Statuses'), value: ALL }, ...(options.data?.statuses || []).map((s) => ({ label: __(s), value: s }))]"
      />
      <Link
        class="form-control w-52"
        doctype="CRM Organization"
        :value="filters.organization"
        :placeholder="__('Organization')"
        @change="(v) => (filters.organization = v || '')"
      />
      <Switch v-model="compare" :label="__('Compare with previous period')" class="!w-auto" />
      <Button
        v-if="hasFilters"
        variant="ghost"
        :label="__('Clear')"
        @click="clearFilters"
      />
      <Button
        v-if="isManager()"
        class="ml-auto"
        icon-left="file-text"
        :label="__('Summary Report')"
        @click="showSummary = true"
      />
    </div>
    <SummaryReportDialog v-if="isManager()" v-model="showSummary" :fromDate="fromDate" :toDate="toDate" />

    <!-- tabs -->
    <div class="flex flex-wrap gap-1 border-b">
      <button
        v-for="t in tabs"
        :key="t.key"
        class="-mb-px border-b-2 px-3 py-2 text-base"
        :class="tab === t.key ? 'border-ink-gray-9 text-ink-gray-9 font-medium' : 'border-transparent text-ink-gray-5 hover:text-ink-gray-8'"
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
</template>
<script setup>
// Calls Performance dashboard of the CRM portal (a "component dashboard", see
// Dashboard/dashboardComponents.js). Data: ouredu_fcrm_customizations
// api/calls_dashboard.py, computed on the server from the calls reports.
import Link from '@/components/Controls/Link.vue'
import OverviewTab from './OverviewTab.vue'
import AgentsTab from './AgentsTab.vue'
import OrganizationsTab from './OrganizationsTab.vue'
import MeetingsTab from './MeetingsTab.vue'
import TalkTimeTab from './TalkTimeTab.vue'
import DetailsTab from './DetailsTab.vue'
import SummaryReportDialog from './SummaryReportDialog.vue'
import { usersStore } from '@/stores/users'
import { FormControl, Switch, createResource } from 'frappe-ui'
import { useStorage } from '@vueuse/core'
import { computed, provide, reactive, ref } from 'vue'

const props = defineProps({
  fromDate: { type: String, default: null },
  toDate: { type: String, default: null },
})

provide('analyticsEmptyText', __('No calls in this period'))

const tabs = [
  { key: 'overview', label: __('Overview'), component: OverviewTab },
  { key: 'agents', label: __('Agent Calls'), component: AgentsTab },
  { key: 'organizations', label: __('Calls vs Organizations'), component: OrganizationsTab },
  { key: 'meetings', label: __('Meetings'), component: MeetingsTab },
  { key: 'talk_time', label: __('Call Quality'), component: TalkTimeTab },
  { key: 'details', label: __('Call Details'), component: DetailsTab },
]
const tab = useStorage('callsDashboardTab', 'overview')
if (!tabs.some((t) => t.key === tab.value)) tab.value = 'overview'

const options = createResource({
  url: 'ouredu_fcrm_customizations.api.calls_dashboard.get_filter_options',
  cache: 'callsDashboardFilterOptions',
  auto: true,
})

// select options can't have an empty value: "all" stands for no filter
const ALL = 'all'
const filters = reactive({ agent: ALL, type: 'Both', status: ALL, organization: '' })
const compare = ref(false)
// summary reports: Sales Managers and System Managers
const { isManager } = usersStore()
const showSummary = ref(false)
const reloadKey = ref(0)

const apiFilters = computed(() => ({
  from_date: props.fromDate,
  to_date: props.toDate,
  agent: filters.agent !== ALL ? filters.agent : undefined,
  type: filters.type || 'Both',
  status: filters.status !== ALL ? filters.status : undefined,
  organization: filters.organization || undefined,
}))

const hasFilters = computed(
  () => filters.agent !== ALL || filters.status !== ALL || filters.organization || filters.type !== 'Both',
)

function clearFilters() {
  Object.assign(filters, { agent: ALL, type: 'Both', status: ALL, organization: '' })
}

// the dashboard page's Refresh button
defineExpose({ reload: () => reloadKey.value++ })
</script>
