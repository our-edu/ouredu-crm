<template>
  <div v-if="health.loading && !health.data" class="p-8 text-center text-base text-ink-gray-5">
    {{ __('Loading...') }}
  </div>
  <div v-else-if="health.data" class="flex flex-col gap-4">
    <div class="text-sm text-ink-gray-5">
      {{ __('Checks over the {0} leads matching the filters.', [health.data.total]) }}
    </div>
    <div class="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-4">
      <div
        v-for="check in health.data.checks"
        :key="check.key"
        class="flex flex-col gap-1 rounded-md border bg-surface-white p-4"
        :class="check.count && check.drill ? 'cursor-pointer hover:bg-surface-gray-1' : ''"
        @click="check.count && openDrill(check.drill, router)"
      >
        <div class="flex items-center justify-between gap-2">
          <div class="text-sm text-ink-gray-5">{{ check.label }}</div>
          <Badge :theme="check.count ? 'orange' : 'green'" :label="check.count ? __('Check') : __('OK')" />
        </div>
        <div class="text-2xl font-semibold text-ink-gray-9">
          {{ fmtNumber(check.count) }}
          <span v-if="health.data.total" class="text-sm font-normal text-ink-gray-5">
            {{ fmtPercent((100 * check.count) / health.data.total) }}
          </span>
        </div>
        <div v-if="check.count" class="text-xs text-ink-gray-5">{{ check.hint }}</div>
      </div>
    </div>

    <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <ChartCard
        :title="__('Forms without an Evaluation Template')"
        :subtitle="__('Their leads can\'t be scored: open a form to create its template')"
        :empty="!health.data.forms_without_template.length"
        :empty-text="__('Every form with leads has a template')"
      >
        <DataTable
          :columns="[
            { key: 'form_name', label: __('Lead Form'), wrap: true },
            { key: 'leads', label: __('Leads'), format: 'number', align: 'right', heat: true },
          ]"
          :rows="health.data.forms_without_template"
          :drill="(row, col) => col.key === 'form_name' && (() => openRoute({ name: 'Marketing Form', params: { formId: row.name } }, router))"
        />
      </ChartCard>
      <ChartCard :title="__('Sync Status')" :subtitle="__('Sync and real-time leads of the channels')">
        <div class="grid grid-cols-2 gap-3 p-4 text-base">
          <div>
            <div class="text-sm text-ink-gray-5">{{ __('Latest lead submitted') }}</div>
            <div class="text-ink-gray-9">{{ when(health.data.sync.last_lead[0]) }}</div>
          </div>
          <div>
            <div class="text-sm text-ink-gray-5">{{ __('Latest lead synced') }}</div>
            <div class="text-ink-gray-9">{{ when(health.data.sync.last_lead[1]) }}</div>
          </div>
          <div>
            <div class="text-sm text-ink-gray-5">{{ __('Webhook events (30 days)') }}</div>
            <div class="flex flex-wrap gap-1">
              <Badge
                v-for="row in health.data.sync.webhook_30_days"
                :key="`${row.channel} ${row.status}`"
                :theme="row.status === 'Failed' ? 'red' : row.status === 'Processed' ? 'green' : 'gray'"
                :label="`${__(row.channel)} ${__(row.status)}: ${row.count}`"
              />
              <span v-if="!health.data.sync.webhook_30_days.length" class="text-ink-gray-9">
                {{ __('None') }}
              </span>
            </div>
          </div>
          <div>
            <div class="text-sm text-ink-gray-5">{{ __('Failed API calls (7 days)') }}</div>
            <button
              v-if="health.data.sync.api_errors_7_days"
              class="text-ink-red-3 underline decoration-dotted underline-offset-4"
              @click="openDrill(health.data.sync.api_errors_drill, router)"
            >
              {{ health.data.sync.api_errors_7_days }}
            </button>
            <div v-else class="text-ink-gray-9">0</div>
          </div>
        </div>
        <DataTable
          :columns="[
            { key: 'account_name', label: __('Ad Account'), wrap: true },
            { key: 'channel', label: __('Channel') },
            { key: 'state', label: __('Enabled') },
            { key: 'synced', label: __('Last Synced') },
          ]"
          :rows="health.data.sync.ad_accounts.map((a) => ({ ...a, state: a.enabled ? __('Yes') : __('No'), synced: when(a.last_leads_synced_at || a.last_synced_at) }))"
        />
        <DataTable
          :columns="[
            { key: 'page_name', label: __('Page'), wrap: true },
            { key: 'channel', label: __('Channel') },
            { key: 'webhook', label: __('Real-time Leads') },
            { key: 'synced', label: __('Forms Synced') },
          ]"
          :rows="health.data.sync.pages.map((p) => ({ ...p, webhook: realtime(p), synced: when(p.last_forms_synced_at) }))"
          :drill="(row, col) => col.key === 'page_name' && (() => openRoute({ name: 'Marketing Page', params: { pageId: row.name } }, router))"
        />
      </ChartCard>
    </div>
  </div>
</template>
<script setup>
// Data Health tab (marketing_dashboard.get_data_health): gaps in the leads' data
// that make the other tabs less accurate, and the state of the channels' sync.
import ChartCard from '@/components/Analytics/ChartCard.vue'
import DataTable from '@/components/Analytics/DataTable.vue'
import { fmtNumber, fmtPercent, openDrill, openRoute, useAnalytics } from '@/components/Analytics/analytics'
import { timeAgo } from '@/utils'
import { Badge } from 'frappe-ui'
import { useRouter } from 'vue-router'

const props = defineProps({
  filters: { type: Object, required: true },
  compare: { type: Boolean, default: false },
})
const router = useRouter()

const health = useAnalytics(
  'fcrm_meta_integration.fcrm_meta_integration.marketing_dashboard.get_data_health',
  () => ({ filters: props.filters }),
)

// Meta sends the leads of a whole page, Snapchat those of each registered form
function realtime(page) {
  if (page.channel === 'Snapchat')
    return __('{0} of {1} forms', [page.realtime_forms, page.active_forms])
  return page.leadgen_webhook_subscribed ? __('Subscribed') : __('Not subscribed')
}

const when = (value) => (value ? __(timeAgo(value)) : __('Never'))
</script>
