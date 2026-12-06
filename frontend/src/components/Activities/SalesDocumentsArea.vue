<template>
  <div
    v-if="documents.loading && !documents.data"
    class="flex flex-1 flex-col items-center justify-center gap-3 text-xl font-medium text-ink-gray-4"
  >
    <LoadingIndicator class="h-6 w-6" />
    <span>{{ __('Loading...') }}</span>
  </div>
  <div v-else-if="documents.data?.length" class="flex flex-col gap-3">
    <div
      v-for="quotation in documents.data"
      :key="quotation.name"
      class="activity rounded-lg border border-outline-gray-modals p-1.5"
    >
      <SalesDocumentRow
        :label="__('Quotation')"
        :document="quotation"
        :status="quotationStatus(quotation)"
        :amount="quotation"
      >
        <template #details>
          {{ formatDate(quotation.transaction_date, 'D MMM YYYY') }}
          <template v-if="quotation.valid_till">
            · {{ __('Valid till {0}', [formatDate(quotation.valid_till, 'D MMM YYYY')]) }}
          </template>
          <template v-if="quotation.customer_accepted">
            · {{ __('Accepted on {0}', [formatDate(quotation.accepted_on, 'D MMM YYYY')]) }}
          </template>
        </template>
        <template #actions>
          <Button
            v-if="canAccept(quotation)"
            :label="__('Mark as Accepted')"
            :loading="accepting === quotation.name"
            @click.stop="confirmAccept(quotation)"
          />
          <!-- accepted, but creating the contract failed: retry -->
          <Button
            v-else-if="canRetryContract(quotation)"
            :label="__('Create Contract')"
            :loading="accepting === quotation.name"
            @click.stop="accept(quotation)"
          />
        </template>
      </SalesDocumentRow>
      <div v-for="contract in quotation.contracts" :key="contract.name" class="ml-6">
        <SalesDocumentRow
          :label="__('Contract')"
          :document="contract"
          :status="documentStatus(contract)"
        >
          <template v-if="contract.start_date" #details>
            {{ formatDate(contract.start_date, 'D MMM YYYY') }}
            <template v-if="contract.end_date">
              – {{ formatDate(contract.end_date, 'D MMM YYYY') }}
            </template>
          </template>
        </SalesDocumentRow>
        <SalesDocumentRow
          v-for="salesOrder in contract.sales_orders"
          :key="salesOrder.name"
          class="ml-6"
          :label="__('Sales Order')"
          :document="salesOrder"
          :status="documentStatus(salesOrder)"
          :amount="salesOrder"
        />
      </div>
    </div>
  </div>
  <EmptyState
    v-else
    :title="emptyTitle"
    :description="emptyDescription"
    :icon="QuotationIcon"
    top="30%"
  />
</template>
<script setup>
import EmptyState from '@/components/ListViews/EmptyState.vue'
import LoadingIndicator from '@/components/Icons/LoadingIndicator.vue'
import SalesDocumentRow from '@/components/Activities/SalesDocumentRow.vue'
import QuotationIcon from '~icons/lucide/file-text'
import { useReadOnly } from '@/composables/readOnly'
import { globalStore } from '@/stores/global'
import { formatDate } from '@/utils'
import { useEventListener } from '@vueuse/core'
import { call, createResource, toast } from 'frappe-ui'
import { computed, ref } from 'vue'

const props = defineProps({
  docname: { type: String, default: '' },
})

const CLOSED_QUOTATION_STATUSES = ['Lost', 'Cancelled', 'Expired']

const { $dialog } = globalStore()
const readOnly = useReadOnly()
const accepting = ref(null)

const documents = createResource({
  url: 'ouredu_fcrm_customizations.api.sales_documents.get_deal_sales_documents',
  params: { deal: props.docname },
  cache: ['deal_sales_documents', props.docname],
  auto: true,
})

// Documents are edited and signed in the ERPNext desk in another tab: reload when the user comes back.
useEventListener(window, 'focus', () => documents.reload())

const emptyTitle = computed(() =>
  documents.error ? __('Could not load documents') : __('No Quotations'),
)

const emptyDescription = computed(() =>
  documents.error
    ? documents.error.messages?.[0] || __('Try again later.')
    : __('Quotations created in ERPNext for this deal will appear here.'),
)

function quotationStatus(quotation) {
  return quotation.customer_accepted ? 'Accepted' : documentStatus(quotation)
}

function documentStatus(doc) {
  if (doc.docstatus === 0) return 'Draft'
  if (doc.docstatus === 2) return 'Cancelled'
  return doc.status
}

function canAccept(quotation) {
  return (
    !readOnly.value &&
    quotation.docstatus === 1 &&
    !quotation.customer_accepted &&
    !CLOSED_QUOTATION_STATUSES.includes(quotation.status) &&
    // a deal has one accepted quotation
    !documents.data.some((q) => q.customer_accepted)
  )
}

function canRetryContract(quotation) {
  return !readOnly.value && quotation.customer_accepted && !quotation.contracts.length
}

function confirmAccept(quotation) {
  $dialog({
    title: __('Mark as Accepted'),
    message: __(
      'Did the customer accept quotation {0}? A draft contract will be created in ERPNext.',
      [quotation.name],
    ),
    actions: [
      {
        label: __('Mark as Accepted'),
        variant: 'solid',
        onClick(close) {
          close()
          accept(quotation)
        },
      },
    ],
  })
}

async function accept(quotation) {
  accepting.value = quotation.name
  try {
    const contract = await call(
      'ouredu_fcrm_customizations.api.sales_documents.mark_quotation_accepted',
      { deal: props.docname, quotation: quotation.name },
    )
    toast.success(__('Contract {0} created', [contract]))
  } catch (e) {
    toast.error(e.messages?.[0] || __('Could not mark the quotation as accepted'))
  } finally {
    accepting.value = null
    documents.reload()
  }
}
</script>
