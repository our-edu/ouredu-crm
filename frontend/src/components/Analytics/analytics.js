// Analytics kit of the CRM portal dashboards: data resources, formatting, colours
// and drill-downs. Numbers are computed on the server (crm.api.analytics and the
// dashboards' own APIs); this module only loads, formats and navigates.
import { createResource } from 'frappe-ui'
import { watch } from 'vue'

export const ANALYTICS_API = 'crm.api.analytics'

// A resource of a dashboard API method (full dotted path); `params` returns the
// call's arguments, `filters` (an object) is sent as JSON.
export function analyticsResource(url, params, onSuccess) {
  return createResource({
    url,
    makeParams: () => {
      const p = params()
      return { ...p, filters: JSON.stringify(p.filters || {}) }
    },
    auto: true,
    onSuccess,
  })
}

// A resource that reloads whenever its parameters (filters, options) change.
export function useAnalytics(url, params, onSuccess) {
  const resource = analyticsResource(url, params, onSuccess)
  watch(
    () => JSON.stringify(params()),
    () => resource.reload(),
  )
  return resource
}

// A generic analytics endpoint (describe | kpis | trend | breakdown | table) on a
// dataset registered with the `crm_analytics_datasets` hook.
export function useDataset(dataset, method, params, onSuccess) {
  return useAnalytics(`${ANALYTICS_API}.${method}`, () => ({ dataset, ...params() }), onSuccess)
}

// --- formatting -------------------------------------------------------------

export const fmtNumber = (v) =>
  v == null ? '-' : Number(v).toLocaleString(undefined, { maximumFractionDigits: 2 })
export const fmtPercent = (v) => (v == null ? '-' : `${fmtNumber(Math.round(v * 10) / 10)}%`)

// seconds -> "1h 05m", "4m 12s", "38s"
export function fmtDuration(seconds) {
  if (seconds == null) return '-'
  seconds = Math.round(Number(seconds))
  const h = Math.floor(seconds / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  const s = seconds % 60
  if (h) return `${h}h ${String(m).padStart(2, '0')}m`
  if (m) return `${m}m ${String(s).padStart(2, '0')}s`
  return `${s}s`
}

export const FORMATS = { number: fmtNumber, percent: fmtPercent, duration: fmtDuration }
export const formatter = (format) => FORMATS[format] || fmtNumber

// --- colours ----------------------------------------------------------------

export const PALETTE = [
  '#318AD8', '#48BB74', '#F6A609', '#9C45E3', '#2EC4B6',
  '#E86C9A', '#F97316', '#7F8C9A', '#4A5FD6', '#B7791F',
]
export const MUTED = '#C6CED6'

// fixed colours of known dimension values, so a value has the same colour everywhere
const DIMENSION_COLORS = {
  status: {
    Completed: '#48BB74',
    'No Answer': '#F6A609',
    Busy: '#F97316',
    Failed: '#F56B6B',
    'In Progress': '#318AD8',
    Initiated: '#9C45E3',
    Ringing: '#2EC4B6',
    Queued: '#7F8C9A',
    Canceled: '#A0AEC0',
    'Wrong Number': '#E86C9A',
  },
  type: { Outgoing: '#318AD8', Incoming: '#9C45E3' },
  quality: { mql: '#48BB74', not_mql: '#F56B6B', not_evaluated: MUTED },
  platform: { fb: '#318AD8', ig: '#E86C9A', an: '#F6A609', msg: '#9C45E3', snapchat: '#F7D154' },
  channel: { Meta: '#318AD8', Snapchat: '#F7D154' },
  organic: { 0: '#318AD8', 1: '#48BB74' },
}

export function colorFor(dimension, key, index = 0) {
  const color = DIMENSION_COLORS[dimension]?.[key]
  return color || PALETTE[index % PALETTE.length]
}

// --- drill-down -------------------------------------------------------------

// doctype -> CRM portal list route; other doctypes open their desk list
export const PORTAL_LISTS = {
  'CRM Call Log': 'Call Logs',
  'CRM Lead': 'Leads',
  'CRM Deal': 'Deals',
  'CRM Organization': 'Organizations',
  Contact: 'Contacts',
  'Marketing Lead': 'Marketing Leads',
  'Marketing Lead Form': 'Marketing Forms',
  'Marketing Page': 'Marketing Pages',
}

// Open what is behind a clicked number, in a new tab, so the dashboard stays open.
// `drill` from the API (the dashboard's filters narrowed by what was clicked) is
// a list = {doctype, filters}, or a report = {report, filters}.
export function openDrill(drill, router) {
  if (drill) window.open(drillUrl(drill, router), '_blank')
}

// Open a CRM portal page (a vue-router location) in a new tab.
export function openRoute(location, router) {
  window.open(router.resolve(location).href, '_blank')
}

// The desk page of a report, with its filters set.
export function reportUrl({ report, filters }) {
  return `/desk/query-report/${encodeURIComponent(report)}?${new URLSearchParams(filters || {})}`
}

function drillUrl(drill, router) {
  if (drill.report) return reportUrl(drill)
  const route = PORTAL_LISTS[drill.doctype]
  if (route) {
    return router.resolve({ name: route, query: { filters: JSON.stringify(drill.filters) } }).href
  }
  // no CRM portal list (e.g. Event: meetings): the desk list
  const query = new URLSearchParams()
  for (const [key, value] of Object.entries(drill.filters || {})) {
    if (Array.isArray(value)) {
      const [operator, operand] = value
      query.set(key, JSON.stringify([operator === 'between' ? 'Between' : operator, operand]))
    } else {
      query.set(key, value)
    }
  }
  const slug = drill.doctype.toLowerCase().replace(/ /g, '-')
  return `/desk/${slug}?${query.toString()}`
}
