# Copyright (c) 2025, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class CRMDashboard(Document):
	pass


def default_manager_dashboard_layout():
	"""
	Returns the default layout for the CRM Manager Dashboard.
	"""
	return '[{"name":"total_leads","type":"number_chart","tooltip":"Total number of leads","layout":{"x":0,"y":0,"w":4,"h":3,"i":"total_leads"}},{"name":"ongoing_deals","type":"number_chart","tooltip":"Total number of ongoing deals","layout":{"x":8,"y":0,"w":4,"h":3,"i":"ongoing_deals"}},{"name":"won_deals","type":"number_chart","tooltip":"Total number of won deals","layout":{"x":12,"y":0,"w":4,"h":3,"i":"won_deals"}},{"name":"average_won_deal_value","type":"number_chart","tooltip":"Average value of won deals","layout":{"x":16,"y":0,"w":4,"h":3,"i":"average_won_deal_value"}},{"name":"average_deal_value","type":"number_chart","tooltip":"Average deal value of ongoing and won deals","layout":{"x":0,"y":2,"w":4,"h":3,"i":"average_deal_value"}},{"name":"average_time_to_close_a_lead","type":"number_chart","tooltip":"Average time taken to close a lead","layout":{"x":4,"y":0,"w":4,"h":3,"i":"average_time_to_close_a_lead"}},{"name":"average_time_to_close_a_deal","type":"number_chart","layout":{"x":4,"y":2,"w":4,"h":3,"i":"average_time_to_close_a_deal"}},{"name":"spacer","type":"spacer","layout":{"x":8,"y":2,"w":12,"h":3,"i":"spacer"}},{"name":"sales_trend","type":"axis_chart","layout":{"x":0,"y":4,"w":10,"h":9,"i":"sales_trend"}},{"name":"forecasted_revenue","type":"axis_chart","layout":{"x":10,"y":4,"w":10,"h":9,"i":"forecasted_revenue"}},{"name":"funnel_conversion","type":"axis_chart","layout":{"x":0,"y":11,"w":10,"h":9,"i":"funnel_conversion"}},{"name":"deals_by_stage_donut","type":"donut_chart","layout":{"x":10,"y":11,"w":10,"h":9,"i":"deals_by_stage_donut"}},{"name":"lost_deal_reasons","type":"axis_chart","layout":{"x":0,"y":32,"w":20,"h":9,"i":"lost_deal_reasons"}},{"name":"leads_by_source","type":"donut_chart","layout":{"x":0,"y":18,"w":10,"h":9,"i":"leads_by_source"}},{"name":"deals_by_source","type":"donut_chart","layout":{"x":10,"y":18,"w":10,"h":9,"i":"deals_by_source"}},{"name":"deals_by_territory","type":"axis_chart","layout":{"x":0,"y":25,"w":10,"h":9,"i":"deals_by_territory"}},{"name":"deals_by_salesperson","type":"axis_chart","layout":{"x":10,"y":25,"w":10,"h":9,"i":"deals_by_salesperson"}}]'


MANAGER_DASHBOARD = "Manager Dashboard"


def create_default_manager_dashboard(force=False):
	"""
	Creates the default CRM Manager Dashboard if it does not exist.
	"""
	return create_default_dashboard(MANAGER_DASHBOARD, force)


def create_default_dashboard(title: str, force: bool = False) -> str:
	"""
	Creates the CRM Dashboard `title` with its default layout if it does not exist.
	With `force`, resets an existing dashboard to its default layout.
	"""
	if not frappe.db.exists("CRM Dashboard", title):
		doc = frappe.new_doc("CRM Dashboard")
		doc.title = title
		doc.layout = get_default_layout(title)
		doc.insert(ignore_permissions=True)
	else:
		doc = frappe.get_doc("CRM Dashboard", title)
		if force:
			doc.layout = get_default_layout(title)
			doc.save(ignore_permissions=True)
	return doc.layout


def get_default_layout(title: str) -> str:
	"""
	Returns the default layout of a dashboard as a JSON string.

	Apps add their own dashboards with the `crm_default_dashboard_layouts` hook:
	a map of dashboard title to the dotted path of a function that returns the layout.
	"""
	if title == MANAGER_DASHBOARD:
		return default_manager_dashboard_layout()

	layout_methods = get_default_layout_methods().get(title)
	if not layout_methods:
		frappe.throw(_("Dashboard {0} has no default layout").format(title), frappe.DoesNotExistError)

	return frappe.get_attr(layout_methods[-1])()


def get_dashboard_components() -> dict[str, str]:
	"""
	Dashboards rendered by their own frontend component instead of a layout of charts.

	Apps add them with the `crm_dashboard_components` hook: a map of dashboard title to
	the key of a component registered in the frontend (Dashboard/dashboardComponents.js).
	"""
	return {title: keys[-1] for title, keys in (frappe.get_hooks("crm_dashboard_components") or {}).items()}


def get_default_layout_methods() -> dict[str, list[str]]:
	return frappe.get_hooks("crm_default_dashboard_layouts") or {}
