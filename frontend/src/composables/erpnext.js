import { call, createResource, toast } from 'frappe-ui'
import { ref } from 'vue'

// The ERPNext integration is on ("ERPNext CRM Settings" > Enabled).
// Use it to show the deal's Sales tab.
export const erpnextEnabled = ref(false)

createResource({
  url: 'ouredu_fcrm_customizations.api.sales_documents.is_erpnext_enabled',
  cache: 'Is ERPNext Enabled',
  auto: true,
  onSuccess: (data) => {
    erpnextEnabled.value = Boolean(data)
  },
})

// Opens a new ERPNext Quotation for the deal, as the "Create Quotation" deal action does.
export async function createQuotation(deal) {
  try {
    const url = await call(
      'crm.fcrm.doctype.erpnext_crm_settings.erpnext_crm_settings.get_quotation_url',
      { crm_deal: deal.name, organization: deal.organization },
    )
    window.open(url, '_blank')
  } catch (e) {
    toast.error(e.messages?.[0] || __('Error while creating quotation in ERPNext'))
  }
}
