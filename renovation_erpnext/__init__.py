# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import frappe, renovation_core
import frappe.model.db_query

import frappe.core.doctype.sms_settings.sms_settings
from renovation_erpnext.utils.sms_setting import validate_receiver_nos
frappe.core.doctype.sms_settings.sms_settings.validate_receiver_nos = validate_receiver_nos


__version__ = '0.6.1'


def clear_cache():
	from renovation_erpnext.renovation_pos.item import clearAllItemsFromCache
	clearAllItemsFromCache()

def append_user_info_to_response(user):
	# Check if linked to any employee or to any customer and return them
	emp = frappe.get_value("Employee", filters={"user_id": user})
	if emp:
		frappe.local.response["employee"] = emp
	
	contact = frappe.get_value("Contact", filters={"user": user})
	if contact:
		# get customer
		customer = frappe.get_value("Dynamic Link", filters={"parent": contact, "parenttype": "Contact"}, fieldname="link_name")
		if customer:
			frappe.local.response["customer"] = customer

@frappe.whitelist(allow_guest=True)
def get_default_company(user=None):
	from erpnext import get_default_company

	return get_default_company(user)


# For a specific doc & dict,
# this function 
def append_custom_fields(doctype, doc, dict):
	custom_fields = frappe.get_all("Custom Field", filters={"dt": doctype}, fields=["fieldname"])
	
	for f in custom_fields:
		dict.setdefault(f.fieldname, doc.get(f.fieldname))
		
@frappe.whitelist(allow_guest=True)
def query(doctype, *args, **kwargs):
	from renovation_core.db.query import get_list_with_child
	return get_list_with_child(doctype, *args, **kwargs)
