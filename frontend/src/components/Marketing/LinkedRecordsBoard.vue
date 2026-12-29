<template>
  <div v-if="records.error" class="p-5 text-base text-ink-red-4">
    {{ errorMessage(records.error) }}
  </div>
  <div v-else-if="!records.data" class="p-5 text-base text-ink-gray-5">
    {{ __('Loading...') }}
  </div>
  <div v-else class="flex h-full gap-3 overflow-x-auto p-5">
    <section
      v-for="column in columns"
      :key="column.label"
      class="flex w-72 min-w-72 flex-col gap-2.5 rounded-lg bg-surface-gray-1 p-2.5"
    >
      <div class="flex items-center gap-2 px-1 text-base text-ink-gray-9">
        <component :is="column.icon" class="h-4 w-4" />
        {{ column.label }}
        <span class="text-ink-gray-5">{{ column.total }}</span>
      </div>
      <div class="flex flex-col gap-2 overflow-y-auto">
        <LinkedRecordCard
          v-for="card in column.cards"
          :key="`${card.route.name}-${card.name}`"
          :card="card"
        />
        <div v-if="!column.cards.length" class="px-1 py-3 text-sm text-ink-gray-5">
          {{ __('None') }}
        </div>
        <div v-if="column.hidden" class="px-1 py-1 text-sm text-ink-gray-5">
          {{ __('{0} more not shown', [column.hidden]) }}
        </div>
      </div>
    </section>
  </div>
</template>
<script setup>
// The CRM records behind a marketing lead as a read-only board: organization with its
// contacts, leads, and deals with their quotations and contracts.
import DealsIcon from '@/components/Icons/DealsIcon.vue'
import LeadsIcon from '@/components/Icons/LeadsIcon.vue'
import OrganizationsIcon from '@/components/Icons/OrganizationsIcon.vue'
import LinkedRecordCard from '@/components/Marketing/LinkedRecordCard.vue'
import { errorMessage } from '@/components/Marketing/marketing'
import { statusesStore } from '@/stores/statuses'
import { formatCurrency } from '@/utils/numberFormat.js'
import { computed } from 'vue'

const props = defineProps({
  // resource of portal.get_linked_records
  records: { type: Object, required: true },
})

const { getLeadStatus, getDealStatus } = statusesStore()

const columns = computed(() => {
  const { organization, contacts, leads, deals } = props.records.data
  const organizationCards = organization ? [organizationCard(organization)] : []
  return [
    {
      label: __('Organization & Contacts'),
      icon: OrganizationsIcon,
      cards: [...organizationCards, ...contacts.rows.map(contactCard)],
      total: organizationCards.length + contacts.total,
      hidden: contacts.total - contacts.rows.length,
    },
    column(__('Leads'), LeadsIcon, leads, leadCard),
    column(__('Deals'), DealsIcon, deals, dealCard),
  ]
})

function column(label, icon, { rows, total }, toCard) {
  return { label, icon, cards: rows.map(toCard), total, hidden: total - rows.length }
}

function organizationCard(doc) {
  return {
    name: doc.name,
    type: __('Organization'),
    title: doc.organization_name,
    lines: [doc.custom_country],
    status: doc.custom_flow_status && { label: doc.custom_flow_status },
    route: { name: 'Organization', params: { organizationId: doc.name } },
  }
}

function contactCard(doc) {
  return {
    name: doc.name,
    type: doc.is_lead_contact ? __("This lead's contact") : __('Contact'),
    title: doc.full_name || doc.name,
    lines: [doc.designation, doc.custom_phone_numbers, doc.email_id],
    route: { name: 'Contact', params: { contactId: doc.name } },
  }
}

function leadCard(doc) {
  return {
    name: doc.name,
    type: doc.name,
    title: doc.lead_name || doc.name,
    lines: [doc.mobile_no],
    status: { label: doc.status, color: getLeadStatus(doc.status)?.color },
    route: { name: 'Lead', params: { leadId: doc.name } },
  }
}

function dealCard(doc) {
  return {
    name: doc.name,
    type: doc.name,
    title: doc.organization || doc.lead_name || doc.name,
    lines: [doc.deal_value && formatCurrency(doc.deal_value, '', doc.currency)],
    status: { label: doc.status, color: getDealStatus(doc.status)?.color },
    quotations: doc.quotations,
    route: { name: 'Deal', params: { dealId: doc.name } },
  }
}
</script>
