"""Downloads of the dashboards' cards (charts and tables) as Excel files."""

import re

import frappe
from frappe.utils.xlsxutils import make_xlsx

MAX_ROWS = 10000


@frappe.whitelist(methods=["POST"])
def download_xlsx(title: str, columns: list | str, rows: list | str, sheet: str | None = None):
	"""One sheet (`sheet`, else the title): a header row (`columns`), then `rows`
	(lists of cell values). `title` names the file."""
	columns, rows = frappe.parse_json(columns), frappe.parse_json(rows)
	if len(rows) > MAX_ROWS:
		frappe.throw(frappe._("Too many rows to export: {0}").format(len(rows)))

	xlsx = make_xlsx([columns, *rows], sheet_name=sheet_name(sheet or title))
	frappe.response.filename = f"{file_name(title)}.xlsx"
	frappe.response.filecontent = xlsx.getvalue()
	frappe.response.type = "binary"


def sheet_name(title: str) -> str:
	# Excel: at most 31 characters, none of []:*?/\
	return re.sub(r"[\[\]:*?/\\]", " ", title or "Sheet")[:31].strip() or "Sheet"


def file_name(title: str) -> str:
	return re.sub(r'[\\/:*?"<>|]', " ", title or "export").strip()
