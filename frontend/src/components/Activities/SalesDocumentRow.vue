<template>
  <div
    class="flex cursor-pointer items-center gap-4 rounded p-2.5 duration-300 ease-in-out hover:bg-surface-gray-1"
    @click="open"
  >
    <div class="flex flex-1 flex-col gap-1.5 truncate text-base">
      <div class="flex items-center gap-2 truncate">
        <span class="text-ink-gray-5">{{ label }}</span>
        <span class="font-medium text-ink-gray-9">{{ document.name }}</span>
        <Badge :label="__(status)" :theme="statusTheme(status)" variant="subtle" />
      </div>
      <div v-if="$slots.details" class="text-sm text-ink-gray-6">
        <slot name="details" />
      </div>
    </div>
    <slot name="actions" />
    <div v-if="amount" class="shrink-0 text-base font-medium text-ink-gray-9">
      {{ formatCurrency(amount.grand_total, '', amount.currency) }}
    </div>
  </div>
</template>
<script setup>
import { formatCurrency } from '@/utils/numberFormat.js'
import { statusTheme } from '@/utils/salesDocuments'
import { Badge } from 'frappe-ui'

const props = defineProps({
  label: { type: String, required: true },
  // a row of the sales documents API, with its ERPNext `url`
  document: { type: Object, required: true },
  status: { type: String, default: '' },
  // a document with grand_total and currency
  amount: { type: Object, default: null },
})

function open() {
  window.open(props.document.url, '_blank')
}
</script>
