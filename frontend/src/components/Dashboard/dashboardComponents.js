// Dashboards rendered by their own component instead of a layout of charts.
// Keys are registered by apps with the `crm_dashboard_components` hook
// ({dashboard title: key}); get_dashboards() returns the key of each dashboard.
import { defineAsyncComponent } from 'vue'

export const dashboardComponents = {
  calls_performance: defineAsyncComponent(() => import('./Calls/CallsDashboard.vue')),
}
