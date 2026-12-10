<template>
  <div class="flex flex-col h-full overflow-hidden">
    <LayoutHeader>
      <template #left-header>
        <ViewBreadcrumbs v-model="dashboardControls" routeName="Dashboard" />
      </template>
      <template #right-header>
        <Button
          v-if="!editing"
          :label="__('Refresh')"
          :iconLeft="LucideRefreshCcw"
          @click="refresh"
        />
        <Button
          v-if="!editing && isAdmin() && !dashboardComponent"
          :label="__('Edit')"
          :iconLeft="LucidePenLine"
          @click="enableEditing"
        />
        <Button
          v-if="editing"
          :label="__('Chart')"
          iconLeft="plus"
          @click="showAddChartModal = true"
        />
        <Button
          v-if="editing && isAdmin()"
          :label="__('Reset to Default')"
          :iconLeft="LucideUndo2"
          @click="resetToDefault"
        />
        <Button v-if="editing" :label="__('Cancel')" @click="cancel" />
        <Button
          v-if="editing"
          variant="solid"
          :label="__('Save')"
          :disabled="!dirty"
          :loading="saveDashboard.loading"
          @click="save"
        />
      </template>
    </LayoutHeader>

    <div class="p-5 pb-2 flex items-center gap-4">
      <Dropdown
        v-if="!showDatePicker"
        v-model="preset"
        :options="options"
        class="form-control"
        :placeholder="__('Select Range')"
        :button="{
          label: __(preset),
          class:
            '!w-full justify-start [&>span]:mr-auto [&>svg]:text-ink-gray-5',
          variant: 'outline',
          iconRight: 'chevron-down',
          iconLeft: 'calendar',
        }"
      />
      <DateRangePicker
        v-else
        ref="datePickerRef"
        class="!w-48"
        :value="filters.period"
        variant="outline"
        :placeholder="__('Period')"
        :formatter="formatRange"
        @change="
          (v) =>
            updateFilter('period', v, () => {
              showDatePicker = false
              if (!v) {
                filters.period = getLastXDays()
                preset = 'Last 30 Days'
              } else {
                preset = formatter(v)
              }
            })
        "
      >
        <template #prefix>
          <LucideCalendar class="size-4 text-ink-gray-5 mr-2" />
        </template>
      </DateRangePicker>
      <!-- quick periods (Calls Performance dashboard) -->
      <div v-if="dashboardKey === 'calls_performance'" class="flex items-center gap-1">
        <Button
          v-for="period in quickPeriods"
          :key="period.unit"
          :label="period.label"
          :variant="preset === period.label ? 'subtle' : 'ghost'"
          @click="setQuickPeriod(period)"
        />
      </div>
      <Link
        v-if="(isAdmin() || isManager()) && !hasReportCharts && !dashboardComponent"
        class="form-control w-48"
        variant="outline"
        :value="filters.user && getUser(filters.user).full_name"
        doctype="User"
        :filters="{
          name: ['in', users.data.crmUsers?.map((u) => u.name)],
          ignore_user_type: 1,
        }"
        :placeholder="__('Sales User')"
        :hideMe="true"
        @change="(v) => updateFilter('user', v)"
      >
        <template #prefix>
          <UserAvatar
            v-if="filters.user"
            class="mr-2"
            :user="filters.user"
            size="sm"
          />
        </template>
        <template #item-prefix="{ option }">
          <UserAvatar class="mr-2" :user="option.value" size="sm" />
        </template>
        <template #item-label="{ option }">
          <Tooltip :text="option.value">
            <div class="cursor-pointer">
              {{ getUser(option.value).full_name }}
            </div>
          </Tooltip>
        </template>
      </Link>
    </div>

    <div class="w-full overflow-y-scroll">
      <!-- dashboards rendered by their own component (crm_dashboard_components hook) -->
      <component
        :is="dashboardComponent"
        v-if="dashboardComponent"
        ref="componentRef"
        :fromDate="fromDate"
        :toDate="toDate"
      />
      <DashboardGrid
        v-else
        v-if="!dashboardItems.loading && dashboardItems.data"
        v-model="dashboardItems.data"
        class="pt-1"
        :editing="editing"
      />
    </div>
  </div>
  <AddChartModal
    v-if="showAddChartModal"
    v-model="showAddChartModal"
    v-model:items="dashboardItems.data"
  />
</template>

<script setup lang="ts">
import AddChartModal from '@/components/Dashboard/AddChartModal.vue'
import LucideRefreshCcw from '~icons/lucide/refresh-ccw'
import LucideUndo2 from '~icons/lucide/undo-2'
import LucidePenLine from '~icons/lucide/pen-line'
import DashboardGrid from '@/components/Dashboard/DashboardGrid.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import LayoutHeader from '@/components/LayoutHeader.vue'
import Link from '@/components/Controls/Link.vue'
import { usersStore } from '@/stores/users'
import { dashboardComponents } from '@/components/Dashboard/dashboardComponents'
import { copy } from '@/utils'
import { getLastXDays, getCurrentPeriod, formatter, formatRange } from '@/utils/dashboard'
import {
  usePageMeta,
  createResource,
  DateRangePicker,
  Dropdown,
  Tooltip,
} from 'frappe-ui'
import { ref, reactive, computed, provide, watch } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  dashboardName: { type: String, default: 'Manager Dashboard' },
})

const router = useRouter()
const { users, getUser, isManager, isAdmin } = usersStore()

const dashboards = createResource({
  url: 'crm.api.dashboard.get_dashboards',
  cache: 'crm-dashboards-v2', // {name, component} items
  auto: true,
})

const dashboardControls = computed(() => ({
  currentView: { label: props.dashboardName, icon: 'bar-chart-2' },
  viewsDropdownOptions: (dashboards.data || []).map((dashboard) => ({
    label: __(dashboard.name),
    icon: 'bar-chart-2',
    onClick: () =>
      router.push({ name: 'Dashboard', params: { dashboardName: dashboard.name } }),
  })),
}))

// the component of the current dashboard when it is a "component dashboard"
const dashboardKey = computed(
  () => dashboards.data?.find((d) => d.name === props.dashboardName)?.component,
)
const dashboardComponent = computed(() =>
  dashboardKey.value ? dashboardComponents[dashboardKey.value] || null : null,
)
const componentRef = ref(null)

function refresh() {
  if (dashboardComponent.value) componentRef.value?.reload?.()
  else dashboardItems.reload()
}

const editing = ref(false)

const showDatePicker = ref(false)
const datePickerRef = ref(null)
const preset = ref('Last 30 Days')
const showAddChartModal = ref(false)

const filters = reactive({
  period: getLastXDays(),
  user: null,
})

const fromDate = computed(() => {
  if (!filters.period) return null
  return filters.period.split(',')[0]
})

const toDate = computed(() => {
  if (!filters.period) return null
  return filters.period.split(',')[1]
})

function updateFilter(key: string, value: unknown, callback?: () => void) {
  filters[key] = value
  callback?.()
  reloadItems()
}

// layout dashboards only: component dashboards load their own data
function reloadItems() {
  if (!dashboardComponent.value) dashboardItems.reload()
}

// one click periods beside the range dropdown; the week is Saturday to Friday
const quickPeriods = [
  { unit: 'day', label: __('Today') },
  { unit: 'week', label: __('This Week') },
  { unit: 'month', label: __('This Month') },
]

function setQuickPeriod({ unit, label }) {
  showDatePicker.value = false
  preset.value = label
  filters.period = getCurrentPeriod(unit)
  reloadItems()
}

const options = computed(() => [
  {
    group: 'Presets',
    hideLabel: true,
    items: [
      {
        label: __('Last 7 Days'),
        onClick: () => {
          preset.value = 'Last 7 Days'
          filters.period = getLastXDays(7)
          reloadItems()
        },
      },
      {
        label: __('Last 30 Days'),
        onClick: () => {
          preset.value = 'Last 30 Days'
          filters.period = getLastXDays(30)
          reloadItems()
        },
      },
      {
        label: __('Last 60 Days'),
        onClick: () => {
          preset.value = 'Last 60 Days'
          filters.period = getLastXDays(60)
          reloadItems()
        },
      },
      {
        label: __('Last 90 Days'),
        onClick: () => {
          preset.value = 'Last 90 Days'
          filters.period = getLastXDays(90)
          reloadItems()
        },
      },
    ],
  },
  {
    label: __('Custom Range'),
    onClick: () => {
      showDatePicker.value = true
      setTimeout(() => datePickerRef.value?.open(), 0)
      preset.value = 'Custom Range'
      filters.period = null // Reset period to allow custom date selection
    },
  },
])

const dashboardItems = createResource({
  url: 'crm.api.dashboard.get_dashboard',
  makeParams() {
    return {
      from_date: fromDate.value,
      to_date: toDate.value,
      user: filters.user,
      dashboard: props.dashboardName,
    }
  },
  auto: false,
})

// load the layout once the dashboards (and whether this one is a component) are known
watch(
  () => dashboards.data,
  (data) => data && reloadItems(),
  { immediate: true },
)

// Report charts show all agents and ignore the user filter.
const hasReportCharts = computed(() =>
  dashboardItems.data?.some((item) => item.dashboard_chart),
)

watch(
  () => props.dashboardName,
  () => {
    editing.value = false
    reloadItems()
  },
)

const dirty = computed(() => {
  if (!editing.value) return false
  return JSON.stringify(dashboardItems.data) !== JSON.stringify(oldItems.value)
})

const oldItems = ref([])

provide('fromDate', fromDate)
provide('toDate', toDate)
provide('filters', filters)

function enableEditing() {
  editing.value = true
  oldItems.value = copy(dashboardItems.data)
}

function cancel() {
  editing.value = false
  dashboardItems.data = copy(oldItems.value)
}

const saveDashboard = createResource({
  url: 'frappe.client.set_value',
  method: 'POST',
  onSuccess: () => {
    dashboardItems.reload()
    editing.value = false
  },
})

function save() {
  const dashboardItemsCopy = copy(dashboardItems.data)

  dashboardItemsCopy.forEach((item: Record<string, unknown>) => {
    delete item.data
  })

  saveDashboard.submit({
    doctype: 'CRM Dashboard',
    name: props.dashboardName,
    fieldname: 'layout',
    value: JSON.stringify(dashboardItemsCopy),
  })
}

function resetToDefault() {
  createResource({
    url: 'crm.api.dashboard.reset_to_default',
    params: { dashboard: props.dashboardName },
    auto: true,
    onSuccess: () => {
      dashboardItems.reload()
      editing.value = false
    },
  })
}

usePageMeta(() => {
  return { title: __(props.dashboardName) }
})
</script>
