<template>
  <div class="flex flex-col rounded-md border bg-surface-white" :class="wide ? 'lg:col-span-2' : ''">
    <div class="flex flex-wrap items-start justify-between gap-2 border-b px-4 py-3">
      <div class="min-w-0">
        <div class="truncate text-base font-medium text-ink-gray-9">{{ title }}</div>
        <div v-if="subtitle || report" class="truncate text-sm text-ink-gray-5">
          <template v-if="report">
            {{ __('From the') }}
            <a
              :href="reportUrl(report)"
              target="_blank"
              class="underline decoration-dotted underline-offset-4 hover:text-ink-gray-8"
              >{{ __('{0} report', [__(report.report)]) }}</a
            ><template v-if="subtitle"> · </template>
          </template>
          {{ subtitle }}
        </div>
      </div>
      <div class="flex flex-wrap items-center gap-2"><slot name="actions" /></div>
    </div>
    <div v-if="loading" class="flex h-40 items-center justify-center text-base text-ink-gray-5">
      {{ __('Loading...') }}
    </div>
    <div v-else-if="empty" class="flex h-40 items-center justify-center text-base text-ink-gray-5">
      {{ emptyText || dashboardEmptyText || __('No data for these filters') }}
    </div>
    <slot v-else />
  </div>
</template>
<script setup>
import { inject } from 'vue'
import { reportUrl } from './analytics'

defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  // the report the chart is made from ({report, filters} from the API): a link to it
  report: { type: Object, default: null },
  loading: { type: Boolean, default: false },
  empty: { type: Boolean, default: false },
  wide: { type: Boolean, default: false },
  emptyText: { type: String, default: '' },
})
// a dashboard's own wording of "nothing to show" (provide('analyticsEmptyText', ...))
const dashboardEmptyText = inject('analyticsEmptyText', '')
</script>
