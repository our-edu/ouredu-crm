"""Analytics engine of the CRM portal dashboards.

A *dataset* describes one table to analyse (e.g. CRM Call Log, Marketing Lead):

- ``filters``    what the dashboard can filter it by (agent, campaign, country ...);
- ``dimensions`` what it can be grouped by (agent, day, campaign, score band ...);
- ``metrics``    what can be measured per group (SQL aggregates: calls, MQL rate ...);
- the date column of its period, and the portal list to open for a clicked number
  (the *drill*: doctype + list filters = the dashboard's filters narrowed by the
  clicked group).

Apps register datasets with the ``crm_analytics_datasets`` hook, a map of dataset
name to the dotted path of a function returning a :class:`Dataset`::

    crm_analytics_datasets = {"calls": "my_app.analytics.get_calls_dataset"}

The whitelisted endpoints below (``describe``, ``kpis``, ``trend``, ``breakdown``)
then serve any registered dataset; every number is aggregated with SQL on the
server, and every clickable value carries its ``drill``.
"""

import calendar
import json

import frappe
from frappe import _
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_last_day, getdate, nowdate

WEEKDAYS = [calendar.day_name[(i - 1) % 7] for i in range(7)]  # 0 = Sunday ... 6 = Saturday


class Filter:
	"""A dashboard filter of a dataset.

	kind:
	- ``eq``      ``column = value``;
	- ``in``      ``column IN (values)`` (a list, or one value);
	- ``between`` ``column BETWEEN min AND max`` (a [min, max] pair, either may be empty);
	- ``custom``  ``sql(value) -> (condition, values)`` and ``drill(value) -> {field: filter}``.

	``drill_field``: the list field the filter becomes in a drill (None = not drillable);
	``drill``: ``value -> {field: filter}`` instead, for filters the list can't express
	as one field.
	``ignore``: values meaning "no filter" (e.g. "Both"). ``default``: value when unset.
	"""

	def __init__(
		self,
		column=None,
		label=None,
		kind="eq",
		drill_field=None,
		ignore=(),
		default=None,
		sql=None,
		drill=None,
	):
		self.column = column
		self.label = label
		self.kind = kind
		self.drill_field = drill_field
		self.ignore = tuple(ignore)
		self.default = default
		self.sql = sql
		self.drill = drill

	def active(self, value):
		if value in (None, "", [], ()) or (not isinstance(value, list | tuple) and value in self.ignore):
			return False
		if self.kind == "between":
			return any(v not in (None, "") for v in (value or [])[:2])
		return True

	def values(self, value):
		if isinstance(value, list | tuple):
			return [v for v in value if v not in (None, "")]
		return [value]


class Dimension:
	"""A grouping of a dataset.

	``filter``: the filter key a clicked group sets (the drill narrows it to the group);
	``period``: ``key -> (from_date, to_date)`` narrowing the drill's dates instead
	(day, month); ``labels``: ``keys -> {key: label}``; ``ordered``: groups keep their
	natural order (time) instead of being ranked; ``filter_value``: ``key -> value``
	of the filter for a clicked group (default: the key itself).
	"""

	def __init__(
		self,
		sql,
		label,
		ordered=False,
		labels=None,
		filter=None,
		period=None,
		splittable=True,
		filter_value=None,
	):
		self.sql = sql
		self.filter_value = filter_value
		self.label = label
		self.ordered = ordered
		self.labels = labels
		self.filter = filter
		self.period = period
		self.splittable = splittable


class Metric:
	"""An SQL aggregate over a dataset's rows. ``additive``: the value of several groups
	together is the sum of theirs (counts); ``format``: number | percent | duration."""

	def __init__(self, sql, label, format="number", additive=False):
		self.sql = sql
		self.label = label
		self.format = format
		self.additive = additive


class Dataset:
	def __init__(
		self,
		name,
		label,
		table,
		alias,
		date_column,
		doctype,
		date_field="creation",
		joins="",
		filters=None,
		dimensions=None,
		metrics=None,
		default_period="today",
		permission_doctype=None,
	):
		self.name = name
		self.label = label
		self.table = table
		self.alias = alias
		self.joins = joins
		# SQL expression of the row's date(time), and the list field it is in a drill
		self.date_column = date_column
		self.date_field = date_field
		self.doctype = doctype
		self.filters = filters or {}
		self.dimensions = dimensions or {}
		self.metrics = metrics or {}
		# "today": no dates = today; "all": no dates = no date limit
		self.default_period = default_period
		self.permission_doctype = permission_doctype or doctype

	# --- filters -------------------------------------------------------------

	@property
	def source(self):
		return f"`{self.table}` {self.alias} {self.joins}"

	def check_permission(self):
		frappe.has_permission(self.permission_doctype, "read", throw=True)

	def normalize(self, filters=None):
		"""The filters as a frappe._dict: defaults applied, list values parsed, and a
		from_date <= to_date period (both None for "all time")."""
		filters = frappe._dict(frappe.parse_json(filters) if isinstance(filters, str) else (filters or {}))
		for key, f in self.filters.items():
			value = filters.get(key)
			if isinstance(value, str) and f.kind in ("in", "between") and value.startswith("["):
				value = json.loads(value)
			if value in (None, "") and f.default is not None:
				value = f.default
			filters[key] = value
		if not filters.get("from_date") and not filters.get("to_date"):
			if self.default_period == "all":
				filters.from_date = filters.to_date = None
				return filters
		filters.from_date = str(getdate(filters.get("from_date") or nowdate()))
		filters.to_date = str(getdate(filters.get("to_date") or filters.from_date))
		if filters.from_date > filters.to_date:
			filters.from_date, filters.to_date = filters.to_date, filters.from_date
		return filters

	def conditions(self, filters, skip=()):
		"""(SQL condition, values) selecting the rows matching the filters.
		`skip`: filter keys to ignore."""
		conditions, values = ["1=1"], {}
		if filters.get("from_date"):
			# the days from..to as a range on the column itself: a function on the
			# column (DATE(...)) can't use its index and scans every row
			conditions.append(f"{self.date_column} >= %(from_date)s AND {self.date_column} < %(to_date_next)s")
			values.update(
				from_date=filters.from_date,
				to_date=filters.to_date,
				to_date_next=str(add_days(getdate(filters.to_date), 1)),
			)
		for key, f in self.filters.items():
			value = filters.get(key)
			if key in skip or not f.active(value):
				continue
			if f.kind == "custom":
				condition, custom_values = f.sql(value)
				if condition:
					conditions.append(f"({condition})")
					values.update(custom_values or {})
			elif f.kind == "in":
				conditions.append(f"{f.column} IN %({key})s")
				values[key] = tuple(f.values(value))
			elif f.kind == "between":
				low, high = (list(value) + [None, None])[:2]
				if low not in (None, ""):
					conditions.append(f"{f.column} >= %({key}_min)s")
					values[f"{key}_min"] = flt(low)
				if high not in (None, ""):
					conditions.append(f"{f.column} <= %({key}_max)s")
					values[f"{key}_max"] = flt(high)
			else:
				conditions.append(f"{f.column} = %({key})s")
				values[key] = value
		return " AND ".join(conditions), values

	def previous(self, filters):
		"""The filters moved to the period of the same length right before theirs."""
		if not filters.get("from_date"):
			return None
		from_date, to_date = getdate(filters.from_date), getdate(filters.to_date)
		days = (to_date - from_date).days + 1
		return frappe._dict(
			filters, from_date=str(add_days(from_date, -days)), to_date=str(add_days(from_date, -1))
		)

	# --- labels / drills -----------------------------------------------------

	def labels(self, dimension, keys):
		dim = self.dimensions[dimension]
		if dim.labels:
			return dim.labels(keys)
		return {k: str(k) if k not in (None, "") else _("Not Set") for k in keys}

	def drill(self, filters, period=None, **clicked):
		"""{doctype, filters} of the portal list showing the rows behind a number: the
		dashboard's filters narrowed by the clicked filter values / period."""
		list_filters = {}
		for key, f in self.filters.items():
			value = clicked[key] if key in clicked else filters.get(key)
			if not f.active(value) or not (f.drill_field or f.drill):
				continue
			if f.drill:
				list_filters.update(f.drill(value) or {})
			elif f.kind == "in":
				values = f.values(value)
				list_filters[f.drill_field] = values[0] if len(values) == 1 else ["in", values]
			elif f.kind == "between":
				low, high = (list(value) + [None, None])[:2]
				if low not in (None, "") and high not in (None, ""):
					list_filters[f.drill_field] = ["between", [flt(low), flt(high)]]
				elif low not in (None, ""):
					list_filters[f.drill_field] = [">=", flt(low)]
				else:
					list_filters[f.drill_field] = ["<=", flt(high)]
			else:
				list_filters[f.drill_field] = value
		from_date, to_date = period or (filters.get("from_date"), filters.get("to_date"))
		if from_date:
			list_filters[self.date_field] = ["between", [str(from_date), str(to_date)]]
		return {"doctype": self.doctype, "filters": list_filters}

	def clicked(self, dimension, key):
		"""drill() arguments for a group of a dimension, or None when it can't be
		expressed as list filters (e.g. an hour of the day)."""
		dim = self.dimensions[dimension]
		if dim.filter:
			if key in (None, ""):
				return None
			return {dim.filter: dim.filter_value(key) if dim.filter_value else key}
		if dim.period and key not in (None, ""):
			return {"period": dim.period(key)}
		return None

	def drill_for(self, dimension, key, filters):
		clicked = self.clicked(dimension, key)
		return None if clicked is None else self.drill(filters, **clicked)

	def cell_drill(self, filters, group_by, group, split_by, split):
		clicked = {}
		for dimension, key in ((group_by, group), (split_by, split)):
			clicked.update(self.clicked(dimension, key) or {})
		return self.drill(filters, **clicked)

	def describe(self):
		return {
			"name": self.name,
			"label": _(self.label),
			"filters": [{"key": k, "label": _(f.label or k), "kind": f.kind} for k, f in self.filters.items()],
			"dimensions": [
				{"key": k, "label": _(d.label), "ordered": d.ordered, "splittable": d.splittable}
				for k, d in self.dimensions.items()
			],
			"metrics": [
				{"key": k, "label": _(m.label), "format": m.format, "additive": m.additive}
				for k, m in self.metrics.items()
			],
		}


# --- common dimensions ----------------------------------------------------------------


def day_dimension(date_column, label="Day"):
	return Dimension(f"DATE({date_column})", label, ordered=True, period=lambda k: (str(k), str(k)))


def month_dimension(date_column, label="Month"):
	def period(key):
		first = getdate(f"{key}-01")
		return (str(first), str(get_last_day(first)))

	def labels(keys):
		return {k: getdate(f"{k}-01").strftime("%b %Y") if k else _("Not Set") for k in keys}

	return Dimension(f"DATE_FORMAT({date_column}, '%%Y-%%m')", label, ordered=True, period=period, labels=labels)


def hour_dimension(date_column, label="Hour"):
	return Dimension(
		f"HOUR({date_column})",
		label,
		ordered=True,
		labels=lambda keys: {k: f"{int(k):02d}:00" for k in keys if k is not None},
	)


def weekday_dimension(date_column, label="Weekday"):
	return Dimension(
		f"(DAYOFWEEK({date_column}) - 1)",  # 0 = Sunday ... 6 = Saturday
		label,
		ordered=True,
		labels=lambda keys: {k: _(WEEKDAYS[int(k)]) for k in keys if k is not None},
	)


def doc_titles(doctype, field, empty_label="Not Set"):
	"""labels() of a dimension whose keys are names of `doctype`: their `field`."""

	def labels(keys):
		names = [k for k in keys if k]
		titles = (
			dict(frappe.get_all(doctype, filters={"name": ("in", names)}, fields=["name", field], as_list=True))
			if names
			else {}
		)
		return {k: (titles.get(k) or k) if k else _(empty_label) for k in keys}

	return labels


# --- registry ---------------------------------------------------------------------------


def get_dataset(name):
	paths = (frappe.get_hooks("crm_analytics_datasets") or {}).get(name)
	if not paths:
		frappe.throw(_("Unknown analytics dataset: {0}").format(name))
	path = paths[-1] if isinstance(paths, list) else paths
	return frappe.get_attr(path)()


def _load(dataset, filters):
	dataset = dataset if isinstance(dataset, Dataset) else get_dataset(dataset)
	dataset.check_permission()
	return dataset, dataset.normalize(filters)


def _num(value):
	"""A metric's value rounded, or None when it has none (an average / rate over no rows)."""
	return None if value is None else flt(value, 2)


def _delta(current, previous):
	"""% change, or None when there is nothing to compare with."""
	if previous is None or current is None:
		return None
	if not previous:
		return 100.0 if current else 0.0
	return round((flt(current) - flt(previous)) / flt(previous) * 100, 1)


def _metric_list(dataset, metrics):
	metrics = frappe.parse_json(metrics) if isinstance(metrics, str) and metrics.startswith("[") else metrics
	if isinstance(metrics, str):
		metrics = [metrics]
	metrics = metrics or list(dataset.metrics)
	unknown = [m for m in metrics if m not in dataset.metrics]
	if unknown:
		frappe.throw(_("Unknown metric: {0}").format(", ".join(unknown)))
	return metrics


# --- endpoints ----------------------------------------------------------------------


@frappe.whitelist()
def describe(dataset):
	"""Filters, dimensions and metrics of a dataset (to build an explorer)."""
	dataset = get_dataset(dataset)
	dataset.check_permission()
	return dataset.describe()


@frappe.whitelist()
def kpis(dataset, filters=None, metrics=None, compare=0):
	"""{metric: {label, format, value, previous, delta, drill}} over the filtered rows."""
	dataset, filters = _load(dataset, filters)
	return compute_kpis(dataset, filters, _metric_list(dataset, metrics), cint(compare))


def compute_kpis(dataset, filters, metrics, compare=False):
	def values(f):
		conditions, params = dataset.conditions(f)
		select = ", ".join(f"{dataset.metrics[m].sql} AS `{m}`" for m in metrics)
		return frappe.db.sql(f"SELECT {select} FROM {dataset.source} WHERE {conditions}", params, as_dict=True)[0]

	current = values(filters)
	previous_filters = dataset.previous(filters) if compare else None
	previous = values(previous_filters) if previous_filters else None
	drill = dataset.drill(filters)
	result = {}
	for m in metrics:
		metric = dataset.metrics[m]
		value = _num(current.get(m))
		prev = _num(previous.get(m)) if previous is not None else None
		result[m] = {
			"label": _(metric.label),
			"format": metric.format,
			"value": value,
			"previous": prev,
			"delta": _delta(value, prev),
			"drill": drill,
		}
	return result


@frappe.whitelist()
def trend(dataset, filters=None, metrics=None, by=None):
	"""Metrics over time: per hour for a single day, per month for long or open
	periods, else per day (or the given `by`: hour | day | month). Periods without
	rows are included with zeros."""
	dataset, filters = _load(dataset, filters)
	return compute_trend(dataset, filters, _metric_list(dataset, metrics), by)


def compute_trend(dataset, filters, metrics, by=None):
	if not by:
		if filters.from_date and filters.from_date == filters.to_date:
			by = "hour"
		elif not filters.from_date or date_diff(filters.to_date, filters.from_date) > 92:
			by = "month"
		else:
			by = "day"
	if by not in dataset.dimensions:
		by = "day"
	conditions, values = dataset.conditions(filters)
	select = ", ".join(f"{dataset.metrics[m].sql} AS `{m}`" for m in metrics)
	rows = frappe.db.sql(
		f"SELECT {dataset.dimensions[by].sql} AS k, {select} FROM {dataset.source} WHERE {conditions} GROUP BY k",
		values,
		as_dict=True,
	)
	by_key = {str(r.k): r for r in rows if r.k is not None}
	keys = _period_keys(by, filters, [r.k for r in rows if r.k is not None])
	labels = dataset.labels(by, keys)
	return {
		"by": by,
		"metrics": [{"key": m, "label": _(dataset.metrics[m].label), "format": dataset.metrics[m].format} for m in metrics],
		"points": [
			{
				"key": k,
				"label": labels.get(k, str(k)),
				**{m: _period_value(dataset, m, by_key.get(str(k))) for m in metrics},
				"drill": dataset.drill_for(by, k, filters),
			}
			for k in keys
		],
	}


def _period_value(dataset, metric, row):
	"""A trend point's value: 0 for counts of a period without rows, else None."""
	if row is None:
		return 0 if dataset.metrics[metric].additive else None
	return _num(row.get(metric))


def _period_keys(by, filters, found):
	"""Every hour / day / month of the period (of the data when the period is open)."""
	if by == "hour":
		hours = [int(k) for k in found] or [9, 17]
		return list(range(min(hours), max(hours) + 1))
	if filters.from_date:
		start, end = getdate(filters.from_date), getdate(filters.to_date)
	elif found:
		start = getdate(min(found) if by == "day" else f"{min(found)}-01")
		end = getdate(max(found) if by == "day" else f"{max(found)}-01")
	else:
		return []
	if by == "month":
		keys, month = [], start.replace(day=1)
		while month <= end and len(keys) < 120:
			keys.append(month.strftime("%Y-%m"))
			month = getdate(add_months(month, 1))
		return keys
	return [str(add_days(start, i)) for i in range(min(date_diff(end, start) + 1, 400))]


@frappe.whitelist()
def breakdown(
	dataset, filters=None, metric=None, group_by=None, split_by=None, top=15, sort="desc", compare=0, fill=0
):
	"""`metric` per `group_by` group, optionally split by a second dimension.
	Unordered dimensions keep the `top` groups (0 = all) and gather the rest in
	"Other"; `sort` = desc | asc | alpha. `fill`: a day / month breakdown includes
	the period's days / months without rows."""
	dataset, filters = _load(dataset, filters)
	return compute_breakdown(dataset, filters, metric, group_by, split_by, top, sort, compare, fill)


def compute_breakdown(
	dataset, filters, metric=None, group_by=None, split_by=None, top=15, sort="desc", compare=0, fill=0
):
	metric = metric or next(iter(dataset.metrics))
	group_by = group_by or next(iter(dataset.dimensions))
	if (
		metric not in dataset.metrics
		or group_by not in dataset.dimensions
		or (split_by and split_by not in dataset.dimensions)
	):
		frappe.throw(_("Invalid breakdown"))
	if split_by == group_by:
		split_by = None
	expr, group_expr = dataset.metrics[metric].sql, dataset.dimensions[group_by].sql
	dim = dataset.dimensions[group_by]
	conditions, values = dataset.conditions(filters)

	def grouped(conds, params):
		return {
			r.k: _num(r.v)
			for r in frappe.db.sql(
				f"SELECT {group_expr} AS k, {expr} AS v FROM {dataset.source} WHERE {conds} GROUP BY k",
				params,
				as_dict=True,
			)
		}

	groups = grouped(conditions, values)
	if cint(fill) and group_by in ("day", "month"):
		# the days / months without rows too (as text keys, like the period's)
		groups = {(str(k) if k is not None else None): v for k, v in groups.items()}
		empty = 0 if dataset.metrics[metric].additive else None
		for key in _period_keys(group_by, filters, [k for k in groups if k is not None]):
			groups.setdefault(key, empty)
	labels = dataset.labels(group_by, list(groups))

	if dim.ordered:
		keys = sorted(groups, key=lambda k: (k is None, k))
	elif sort == "alpha":
		keys = sorted(groups, key=lambda k: str(labels.get(k) or "").lower())
	else:
		# groups without a value (None) last
		keys = sorted((k for k in groups if groups[k] is not None), key=lambda k: groups[k], reverse=(sort != "asc"))
		keys += [k for k in groups if groups[k] is None]

	top = cint(top)
	rest = keys[top:] if top and not dim.ordered else []
	keys = keys[: len(keys) - len(rest)]
	other = _other_value(dataset, metric, group_expr, conditions, values, groups, rest) if rest else None

	previous = None
	previous_filters = dataset.previous(filters) if cint(compare) else None
	if previous_filters:
		previous = grouped(*dataset.conditions(previous_filters))

	result = {
		"metric": metric,
		"metric_label": _(dataset.metrics[metric].label),
		"format": dataset.metrics[metric].format,
		"group_by": group_by,
		"split_by": split_by,
		"groups": [
			{
				"key": k,
				"label": labels.get(k),
				"value": groups[k],
				"previous": previous.get(k) if previous is not None else None,
				"drill": dataset.drill_for(group_by, k, filters),
			}
			for k in keys
		],
		"other": {"label": _("Other"), "value": other, "count": len(rest)} if rest else None,
	}
	if split_by:
		result.update(_split(dataset, filters, metric, group_by, split_by, keys, conditions, values))
	return result


@frappe.whitelist()
def table(dataset, filters=None, group_by=None, metrics=None, sort_by=None, sort="desc", top=50):
	"""One row per `group_by` group with every metric of `metrics`, ranked by `sort_by`
	(a metric; time dimensions keep their order), plus the totals row."""
	dataset, filters = _load(dataset, filters)
	return compute_table(dataset, filters, group_by, _metric_list(dataset, metrics), sort_by, sort, top)


def compute_table(dataset, filters, group_by, metrics, sort_by=None, sort="desc", top=50):
	if group_by not in dataset.dimensions:
		frappe.throw(_("Invalid breakdown"))
	dim = dataset.dimensions[group_by]
	sort_by = sort_by if sort_by in metrics else metrics[0]
	conditions, values = dataset.conditions(filters)
	select = ", ".join(f"{dataset.metrics[m].sql} AS `{m}`" for m in metrics)
	rows = frappe.db.sql(
		f"SELECT {dim.sql} AS k, {select} FROM {dataset.source} WHERE {conditions} GROUP BY k",
		values,
		as_dict=True,
	)
	totals = frappe.db.sql(f"SELECT {select} FROM {dataset.source} WHERE {conditions}", values, as_dict=True)[0]
	if dim.ordered:
		rows.sort(key=lambda r: (r.k is None, r.k))
	else:
		rows.sort(key=lambda r: (r.get(sort_by) is not None, flt(r.get(sort_by))), reverse=(sort != "asc"))
	total_rows = len(rows)
	if cint(top) and not dim.ordered:
		rows = rows[: cint(top)]
	labels = dataset.labels(group_by, [r.k for r in rows])
	return {
		"group_by": group_by,
		"group_label": _(dim.label),
		"metrics": [
			{"key": m, "label": _(dataset.metrics[m].label), "format": dataset.metrics[m].format} for m in metrics
		],
		"rows": [
			{
				"key": r.k,
				"label": labels.get(r.k),
				**{m: _num(r.get(m)) for m in metrics},
				"drill": dataset.drill_for(group_by, r.k, filters),
			}
			for r in rows
		],
		"total_rows": total_rows,
		"totals": {m: _num(totals.get(m)) for m in metrics},
		"drill": dataset.drill(filters),
	}


def _other_value(dataset, metric, group_expr, conditions, values, groups, rest):
	"""The metric over the groups gathered in "Other"."""
	if dataset.metrics[metric].additive:
		return flt(sum(groups[k] for k in rest), 2)
	placeholders = ", ".join(f"%(rest_{i})s" for i in range(len(rest)))
	null_clause = f" OR {group_expr} IS NULL" if None in rest else ""
	params = dict(values, **{f"rest_{i}": k for i, k in enumerate(rest)})
	value = frappe.db.sql(
		f"""SELECT {dataset.metrics[metric].sql} FROM {dataset.source}
		WHERE {conditions} AND ({group_expr} IN ({placeholders}){null_clause})""",
		params,
	)[0][0]
	return _num(value)


def _split(dataset, filters, metric, group_by, split_by, keys, conditions, values):
	"""Values of the metric per (group, split) cell, for the kept groups."""
	rows = frappe.db.sql(
		f"""SELECT {dataset.dimensions[group_by].sql} AS g, {dataset.dimensions[split_by].sql} AS s,
			{dataset.metrics[metric].sql} AS v
		FROM {dataset.source} WHERE {conditions} GROUP BY g, s""",
		values,
		as_dict=True,
	)
	kept = set(keys)
	split_keys = sorted({r.s for r in rows if r.g in kept}, key=lambda k: (k is None, str(k)))
	split_labels = dataset.labels(split_by, split_keys)
	cells = {}
	for r in rows:
		if r.g in kept:
			cells.setdefault(str(r.g), {})[str(r.s)] = _num(r.v)
	return {
		"series": [{"key": s, "label": split_labels.get(s)} for s in split_keys],
		"cells": [
			{
				"group": g,
				"split": s,
				"value": cells.get(str(g), {}).get(str(s), 0),
				"drill": dataset.cell_drill(filters, group_by, g, split_by, s),
			}
			for g in keys
			for s in split_keys
		],
	}
