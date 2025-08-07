import frappe


@frappe.whitelist()
def save_submit_doc(doc):
	return """ This method has been DEPRECATED.
	Please send request renovation_core.utils.doc.save_submit_doc"""