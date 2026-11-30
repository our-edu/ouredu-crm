// Calls Performance dashboard: API, formatting, colours and drill-downs.
// All numbers are computed on the server (ouredu_fcrm_customizations
// api/calls_dashboard.py); this module only formats and navigates.
import { createResource } from 'frappe-ui'
import { watch } from 'vue'

const API = 'ouredu_fcrm_customizations.api.calls_dashboard'

// A resource of the calls dashboard API; `params` returns the call's arguments.
export function callsResource(method, params, onSuccess) {
  return createResource({
    url: `${API}.${method}`,
    makeParams: () => {
      const p = params()
      return { ...p, filters: JSON.stringify(p.filters || {}) }
    },
    auto: true,
    onSuccess,
  })
}

// A resource that reloads whenever its parameters (filters, tab options) change.
export function useCallsData(method, params, onSuccess) {
  const resource = callsResource(method, params, onSuccess)
  watch(
    () => JSON.stringify(params()),
    () => resource.reload(),
  )
  return resource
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

// --- colours ----------------------------------------------------------------

export const PALETTE = [
  '#318AD8', '#48BB74', '#F6A609', '#9C45E3', '#2EC4B6',
  '#E86C9A', '#F97316', '#7F8C9A', '#4A5FD6', '#B7791F',
]
const STATUS_COLORS = {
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
}
const TYPE_COLORS = { Outgoing: '#318AD8', Incoming: '#9C45E3' }

export function colorFor(dimension, key, index = 0) {
  if (dimension === 'status' && STATUS_COLORS[key]) return STATUS_COLORS[key]
  if (dimension === 'type' && TYPE_COLORS[key]) return TYPE_COLORS[key]
  return PALETTE[index % PALETTE.length]
}

// --- drill-down -------------------------------------------------------------

// Open the list behind a clicked number: `drill` = {doctype, filters} from the API
// (the dashboard's filters narrowed by what was clicked).
export function openDrill(drill, router) {
  if (!drill) return
  if (drill.doctype === 'CRM Call Log') {
    router.push({ name: 'Call Logs', query: { filters: JSON.stringify(drill.filters) } })
    return
  }
  // other doctypes (e.g. Event: meetings) have no CRM portal list: open the desk list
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
  window.open(`/desk/${slug}?${query.toString()}`, '_blank')
}
