import frappe
from frappe import _

CRM_ALLOWED_ROLES = ["System Manager", "Sales Manager", "Sales User"]


def get_crm_portal_roles():
	"""Roles that may open the CRM portal: the CRM's own roles plus the roles other
	apps add with the `crm_portal_roles` hook (a list of role names), e.g. a
	marketing team that only uses part of the portal. What such a role can see and
	change in the portal is up to its role permissions (and the app that adds it)."""
	extra = [role for role in frappe.get_hooks("crm_portal_roles") or [] if role not in CRM_ALLOWED_ROLES]
	return CRM_ALLOWED_ROLES + extra


def get_session_role_flags():
	roles = set(frappe.get_roles())

	if not roles.intersection(set(get_crm_portal_roles())):
		frappe.throw(_("You are not permitted to access CRM resources."), frappe.PermissionError)

	return {
		"is_system_manager": "System Manager" in roles,
		"is_sales_manager": "Sales Manager" in roles and "System Manager" not in roles,
		"is_sales_user": "Sales User" in roles
		and "Sales Manager" not in roles
		and "System Manager" not in roles,
	}


@frappe.whitelist()
def get_users():
	session_roles = get_session_role_flags()

	users = frappe.qb.get_query(
		"User",
		fields=[
			"name",
			"email",
			"enabled",
			"user_image",
			"first_name",
			"last_name",
			"full_name",
			"user_type",
			"language",
		],
		order_by="full_name asc",
		distinct=True,
		filters={"enabled": 1},
	).run(as_dict=1)

	crm_users = []
	# users of a portal role added by another app (crm_portal_roles hook): they may
	# open the portal, but aren't sales users (not offered as assignees etc.)
	extra_portal_roles = set(get_crm_portal_roles()) - set(CRM_ALLOWED_ROLES)
	portal_only_users = []
	system_language = frappe.db.get_single_value("System Settings", "language")

	for user in users:
		if frappe.session.user == user.name:
			user.session_user = True

		user.roles = frappe.get_roles(user.name)

		user.role = ""

		if "System Manager" in user.roles:
			user.role = "System Manager"
		elif "Sales Manager" in user.roles:
			user.role = "Sales Manager"
		elif "Sales User" in user.roles:
			user.role = "Sales User"
		elif "Guest" in user.roles:
			user.role = "Guest"

		if frappe.session.user == user.name:
			user.session_user = True

		user.is_telephony_agent = frappe.db.exists("CRM Telephony Agent", {"user": user.name})
		user.language = user.language or system_language

		if user.role in ("System Manager", "Sales Manager", "Sales User"):
			crm_users.append(user)
		elif extra_portal_roles.intersection(user.roles):
			user.is_portal_user = True
			portal_only_users.append(user)

	if not session_roles["is_system_manager"]:
		users = crm_users + portal_only_users

	return users, crm_users


@frappe.whitelist()
def get_organizations():
	get_session_role_flags()

	organizations = frappe.qb.get_query(
		"CRM Organization",
		fields=["*"],
		order_by="name asc",
		distinct=True,
	).run(as_dict=1)

	return organizations
