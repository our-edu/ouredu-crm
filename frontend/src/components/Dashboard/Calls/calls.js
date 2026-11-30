// Calls Performance dashboard: its API (ouredu_fcrm_customizations
// api/calls_dashboard.py) plus the analytics kit (formatting, colours, drills).
import { analyticsResource, useAnalytics } from '@/components/Analytics/analytics'

export {
  FORMATS,
  PALETTE,
  colorFor,
  fmtDuration,
  fmtNumber,
  fmtPercent,
  openDrill,
} from '@/components/Analytics/analytics'

const API = 'ouredu_fcrm_customizations.api.calls_dashboard'

// A resource of the calls dashboard API; `params` returns the call's arguments.
export const callsResource = (method, params, onSuccess) =>
  analyticsResource(`${API}.${method}`, params, onSuccess)

// A resource that reloads whenever its parameters (filters, tab options) change.
export const useCallsData = (method, params, onSuccess) =>
  useAnalytics(`${API}.${method}`, params, onSuccess)
