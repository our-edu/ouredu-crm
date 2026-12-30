<template>
  <Button
    v-if="summary.can_edit_reach_note && !doc.organization"
    :label="
      doc.not_interested ? __('Mark as Interested') : __('Mark as Not Interested')
    "
    :loading="saving"
    @click="toggleNotInterested"
  />
  <Button
    v-if="canConvert"
    variant="solid"
    :label="__('Convert to Org')"
    @click="showConvertModal = true"
  />
  <ConvertLeadModal
    v-if="showConvertModal"
    v-model="showConvertModal"
    :lead="doc.name"
    :answers="summary.answers || []"
    @converted="emit('changed')"
  />
</template>
<script setup>
// Header buttons of a marketing lead for the sales team: conversion to an organization,
// and "not interested".
import ConvertLeadModal from '@/components/Marketing/ConvertLeadModal.vue'
import {
  marketingApi,
  runMarketingAction,
} from '@/components/Marketing/marketing'
import { Button } from 'frappe-ui'
import { computed, ref } from 'vue'

const props = defineProps({
  // the Marketing Lead
  doc: { type: Object, required: true },
  // result of portal.get_lead_summary
  summary: { type: Object, required: true },
})
const emit = defineEmits(['changed'])

const saving = ref(false)
const showConvertModal = ref(false)

const canConvert = computed(
  () =>
    props.summary.can_convert &&
    !props.summary.links?.organization &&
    !props.doc.not_interested,
)

async function toggleNotInterested() {
  const not_interested = props.doc.not_interested ? 0 : 1
  saving.value = true
  const result = await runMarketingAction({
    run: () =>
      marketingApi('set_not_interested', { lead: props.doc.name, not_interested }),
    success: () =>
      not_interested
        ? __('Lead marked as not interested')
        : __('Lead marked as interested'),
  })
  saving.value = false
  if (result) emit('changed')
}
</script>
