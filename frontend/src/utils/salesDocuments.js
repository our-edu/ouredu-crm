// Status shown for the ERPNext documents of a deal (quotations, contracts, sales orders)
const STATUS_THEMES = {
  Accepted: 'green',
  Ordered: 'green',
  Active: 'green',
  Completed: 'green',
  Open: 'orange',
  Unsigned: 'orange',
  'On Hold': 'orange',
  'To Deliver and Bill': 'blue',
  'To Bill': 'blue',
  'To Deliver': 'blue',
  Replied: 'blue',
  'Partially Ordered': 'blue',
  Lost: 'red',
  Cancelled: 'red',
}

export function statusTheme(status) {
  return STATUS_THEMES[status] || 'gray'
}

export function quotationStatus(quotation) {
  return quotation.customer_accepted ? 'Accepted' : documentStatus(quotation)
}

export function documentStatus(doc) {
  if (doc.docstatus === 0) return 'Draft'
  if (doc.docstatus === 2) return 'Cancelled'
  return doc.status
}
