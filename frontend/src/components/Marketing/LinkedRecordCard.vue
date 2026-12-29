<template>
  <router-link
    :to="card.route"
    class="flex flex-col gap-1.5 rounded-lg border bg-surface-white p-3 text-base hover:border-outline-gray-3"
  >
    <div
      class="flex flex-wrap items-center justify-between gap-x-2 gap-y-1 text-sm text-ink-gray-5"
    >
      <span>{{ card.type }}</span>
      <span v-if="card.status" class="flex shrink-0 items-center gap-1 text-ink-gray-8">
        <IndicatorIcon v-if="card.status.color" :class="card.status.color" />
        {{ __(card.status.label) }}
      </span>
    </div>
    <div dir="auto" class="break-words text-left font-medium text-ink-gray-9">
      {{ card.title }}
    </div>
    <div
      v-for="line in card.lines.filter(Boolean)"
      :key="line"
      class="break-words text-sm text-ink-gray-6"
    >
      {{ line }}
    </div>
    <div
      v-if="documents.length"
      class="mt-1 flex flex-col gap-1.5 border-t pt-2 text-sm"
    >
      <div
        v-for="doc in documents"
        :key="doc.name"
        class="flex items-center justify-between gap-2"
      >
        <div class="min-w-0 break-words">
          <div class="text-ink-gray-5">{{ doc.label }}</div>
          <div class="text-ink-gray-8">{{ doc.name }}</div>
        </div>
        <Badge class="shrink-0" :label="__(doc.status)" :theme="statusTheme(doc.status)" />
      </div>
    </div>
  </router-link>
</template>
<script setup>
// A card of the linked records board; opens its record. A deal's quotations and
// contracts are only listed: they are handled in the deal's Sales tab.
import IndicatorIcon from '@/components/Icons/IndicatorIcon.vue'
import {
  documentStatus,
  quotationStatus,
  statusTheme,
} from '@/utils/salesDocuments'
import { Badge } from 'frappe-ui'
import { computed } from 'vue'

const props = defineProps({
  // { name, type, title, lines, status?: { label, color? }, quotations?, route }
  card: { type: Object, required: true },
})

const documents = computed(() =>
  (props.card.quotations || []).flatMap((quotation) => [
    {
      name: quotation.name,
      label: __('Quotation'),
      status: quotationStatus(quotation),
    },
    ...quotation.contracts.map((contract) => ({
      name: contract.name,
      label: __('Contract'),
      status: documentStatus(contract),
    })),
  ]),
)
</script>
