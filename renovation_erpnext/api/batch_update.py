import frappe

@frappe.whitelist()
def batch_update(docs, commit_each_doc=True):
    return """ This method has been DEPRECATED.
	Please send request renovation_core.utils.batch_update.batch_update"""
