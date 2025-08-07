import frappe
from frappe.model.naming import set_new_name

@frappe.whitelist()
def get_new_name(doctype):
	doc = frappe.get_doc({"doctype": doctype, "docstatus": 0})
	set_new_name(doc)
	return doc.name