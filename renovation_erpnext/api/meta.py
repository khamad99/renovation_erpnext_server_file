import frappe

def get_meta(doctype):
	return """ This method has been DEPRECATED.
	Please send request renovation_core.meta.get_meta"""

@frappe.whitelist(allow_guest=True)
def get_bundle(doctype):
	return """ This method has been DEPRECATED.
	Please send request renovation_core.meta.get_bundle"""

def clear_meta_cache(doctype):
	return """ This method has been DEPRECATED.
	Please send request renovation_core.meta.clear_meta_cache"""

def clear_all_meta_cache():
	return """ This method has been DEPRECATED.
	Please send request renovation_core.meta.clear_all_meta_cache"""
