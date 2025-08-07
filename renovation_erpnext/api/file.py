import frappe

@frappe.whitelist()
def get_attachments(doctype, name, only_images=False, ignore_permissions=False):
	return """ This method has been DEPRECATED.
	Please send request renovation_core.utils.images.get_attachments"""