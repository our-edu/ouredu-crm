"""Show Frappe "Dashboard Chart" records of type Report on the CRM dashboard.

A layout item of a CRM Dashboard refers to such a chart by its `dashboard_chart` key.
"""

import json

import frappe
from frappe import _
from frappe.desk.query_report import get_columns_dict, run

GRID_COLUMNS = 20
CHART_HEIGHT = 10
DONUT_TYPES = ("Pie", "Donut", "Percentage")
SERIES_TYPES = {"Bar": "bar", "Line": "line"}


def build_layout_from_dashboard(dashboard_name: str) -> str:
	"""Return a CRM Dashboard layout (JSON) with the Report charts of a Frappe Dashboard.

	Keeps the chart order and the Half/Full chart widths of the Frappe Dashboard.
	"""
	dashboard = frappe.get_doc("Dashboard", dashboard_name)
	layout = []
	x = y = 0

	for link in dashboard.charts:
		chart = ReportChart(link.chart)
		if not chart.is_supported:
			continue

		width = GRID_COLUMNS if link.width == "Full" else GRID_COLUMNS // 2
		if x + width > GRID_COLUMNS:
			x, y = 0, y + CHART_HEIGHT

		layout.append(chart.get_layout_item(x, y, width, CHART_HEIGHT))
		x += width

	return json.dumps(layout)


class ReportChart:
	"""A Dashboard Chart of type Report, converted to a frappe-ui chart config."""

	def __init__(self, chart_name: str):
		self.chart = frappe.get_cached_doc("Dashboard Chart", chart_name)

	@property
	def is_supported(self) -> bool:
		return self.chart.chart_type == "Report" and bool(self.chart.x_field and self.chart.y_axis)

	@property
	def item_type(self) -> str:
		return "donut_chart" if self.chart.type in DONUT_TYPES else "axis_chart"

	def get_layout_item(self, x: int, y: int, width: int, height: int) -> dict:
		name = frappe.scrub(self.chart.name)
		return {
			"name": name,
			"type": self.item_type,
			"dashboard_chart": self.chart.name,
			"layout": {"x": x, "y": y, "w": width, "h": height, "i": name},
		}

	def get_config(self, from_date: str, to_date: str) -> dict | None:
		if not self.is_supported:
			return None

		result = self.run_report(from_date, to_date)
		columns = get_columns_dict(result.get("columns") or [])
		rows = [self.as_dict(row, columns) for row in result.get("result") or []]
		# The report's total row would show as one more bar.
		if result.get("add_total_row") and rows:
			rows.pop()

		if self.item_type == "donut_chart":
			return self.get_donut_config(rows)
		return self.get_axis_config(rows, columns)

	def run_report(self, from_date: str, to_date: str) -> dict:
		# Dynamic filters are JS expressions, mostly for dates. The dashboard period replaces them.
		filters = frappe.parse_json(self.chart.filters_json or "{}")
		filters.update({"from_date": from_date, "to_date": to_date})

		return run(
			self.chart.report_name,
			filters=filters,
			ignore_prepared_report=True,
			are_default_filters=False,
		)

	def get_axis_config(self, rows: list[dict], columns: dict) -> dict:
		x_label = self.get_label(self.chart.x_field, columns)
		series = [self.get_series(y_axis, columns) for y_axis in self.chart.y_axis]

		# Series names are the data keys, so that the legend shows column labels.
		data = []
		for row in rows:
			item = {x_label: row.get(self.chart.x_field)}
			for y_axis, serie in zip(self.chart.y_axis, series, strict=True):
				item[serie["name"]] = row.get(y_axis.y_field) or 0
			data.append(item)

		config = {
			"data": data,
			"title": _(self.chart.chart_name),
			"xAxis": {"key": x_label, "type": "time" if self.chart.timeseries else "category"},
			"yAxis": {},
			"series": series,
		}
		if any(serie.get("axis") == "y2" for serie in series):
			config["y2Axis"] = {"title": _("Percent")}

		return config

	def get_series(self, y_axis, columns: dict) -> dict:
		series = {
			"name": self.get_label(y_axis.y_field, columns),
			"type": SERIES_TYPES.get(self.chart.type, "bar"),
		}
		if y_axis.color:
			series["color"] = y_axis.color
		# The values on the bars, as in their tooltips.
		if series["type"] == "bar":
			series["showDataLabels"] = True
		# Percentages on the count axis would be flattened, so they get their own axis.
		if columns.get(y_axis.y_field, {}).get("fieldtype") == "Percent":
			series["axis"] = "y2"
		return series

	def get_donut_config(self, rows: list[dict]) -> dict:
		return {
			"data": rows,
			"title": _(self.chart.chart_name),
			"categoryColumn": self.chart.x_field,
			"valueColumn": self.chart.y_axis[0].y_field,
		}

	@staticmethod
	def get_label(fieldname: str, columns: dict) -> str:
		return _(columns.get(fieldname, {}).get("label") or frappe.unscrub(fieldname))

	@staticmethod
	def as_dict(row, columns: dict) -> dict:
		if isinstance(row, dict):
			return row
		return {columns[idx].fieldname: value for idx, value in enumerate(row) if idx in columns}
