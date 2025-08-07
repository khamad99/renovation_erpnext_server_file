import frappe
from erpnext import get_default_company
from erpnext.stock.get_item_details import get_pos_profile as erpnext_get_pos_profile

@frappe.whitelist()
def get_pos_profile():
	user = frappe.session.user # current user
	company = get_default_company(user=user)
	
	pos_profile = erpnext_get_pos_profile(company, user=user)
	if pos_profile and pos_profile.get('name'):
		pos_profile = frappe.get_doc('POS Profile', pos_profile.get('name'))
		return pos_profile.as_dict()