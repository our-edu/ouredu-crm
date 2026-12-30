// Marketing Workflow (lead ads): Pages, Forms and Leads of Meta and Snapchat, synced by the
// fcrm_meta_integration app. One place for their doctypes, routes and API methods.
import { call, toast } from 'frappe-ui'
import { createDialog } from '@/utils/dialogs'
import { usersStore } from '@/stores/users'

const API = 'fcrm_meta_integration.fcrm_meta_integration.portal'

export const MARKETING_ROLES = ['Marketing Manager', 'Marketing User']

export const marketing = {
  pages: {
    doctype: 'Marketing Page',
    // shown as "Accounts" (the Facebook Pages and Snapchat ad accounts the leads come from)
    label: 'Accounts',
    listLabel: 'Marketing Accounts',
    listRoute: 'Marketing Pages',
    docRoute: 'Marketing Page',
    param: 'pageId',
    titleField: 'page_name',
    emptyIcon: 'flag',
  },
  forms: {
    doctype: 'Marketing Lead Form',
    label: 'Forms',
    listRoute: 'Marketing Forms',
    docRoute: 'Marketing Form',
    param: 'formId',
    titleField: 'form_name',
    emptyIcon: 'clipboard',
  },
  leads: {
    doctype: 'Marketing Lead',
    label: 'Leads',
    listRoute: 'Marketing Leads',
    docRoute: 'Marketing Lead',
    param: 'leadId',
    titleField: 'lead_id',
    emptyIcon: 'user-plus',
  },
}

// Sales workflow pages a marketing-only user may open (read-only). WA Leads
// still needs the WhatsApp Manager role, like for everyone else.
export const MARKETING_SALES_ROUTES = ['Leads', 'Lead', 'Deals', 'Deal', 'WA Leads']
const FULL_ACCESS_ROLES = ['Sales Manager', 'System Manager']

// A marketing team member without a sales / admin role: sees only Leads, Deals and
// WA Leads of the sales workflow, read-only (enforced on the server too: fcrm_meta_integration
// marketing_access.py).
export function isMarketingOnly() {
  const { hasRole } = usersStore()
  return (
    MARKETING_ROLES.some((role) => hasRole(role)) &&
    !FULL_ACCESS_ROLES.some((role) => hasRole(role))
  )
}

// May a marketing-only user open this route?
export function marketingOnlyCanOpen(routeName) {
  const name = String(routeName || '')
  return (
    MARKETING_SALES_ROUTES.includes(name) ||
    name.startsWith('Marketing ') ||
    ['Not Permitted', 'Invalid Page', 'Notifications'].includes(name)
  )
}

export function canUseMarketing() {
  const { hasRole, isAdmin } = usersStore()
  return isAdmin() || MARKETING_ROLES.some((role) => hasRole(role))
}

// The sales team contacts the marketing leads: it opens only these pages of the
// Marketing Workflow.
const SALES_MARKETING_ROUTES = ['Marketing Leads', 'Marketing Lead']

// May the user open this page of the Marketing Workflow?
export function canOpenMarketingRoute(routeName) {
  const { hasRole } = usersStore()
  return (
    canUseMarketing() ||
    (hasRole('Sales User') && SALES_MARKETING_ROUTES.includes(routeName))
  )
}

export function marketingApi(method, args = {}) {
  return call(`${API}.${method}`, args)
}

// Run an action with a confirmation dialog (when `confirm` is given), report
// the outcome as a toast and return the result (undefined when it failed).
export async function runMarketingAction({ confirm, run, success }) {
  const execute = async () => {
    try {
      const result = await run()
      const message = success ? success(result) : null
      if (message) toast.success(message)
      return result
    } catch (error) {
      toast.error(errorMessage(error))
    }
  }
  if (!confirm) return execute()

  return new Promise((resolve) => {
    createDialog({
      title: confirm.title,
      message: confirm.message,
      actions: [
        {
          label: confirm.label || __('Continue'),
          variant: 'solid',
          onClick: async (context) => {
            context.close()
            resolve(await execute())
          },
        },
      ],
    })
  })
}

export function errorMessage(error) {
  const message = error?.messages?.[0] || error?.message || String(error)
  // server messages can contain HTML (e.g. <br>): show them as plain text
  const div = document.createElement('div')
  div.innerHTML = message
  return div.textContent || div.innerText || message
}
