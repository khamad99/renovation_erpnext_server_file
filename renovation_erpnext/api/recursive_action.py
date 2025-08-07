from __future__ import unicode_literals

import frappe


@frappe.whitelist()
def recursive_delete(doctype, docname, **kwargs):
    return """ This method has been DEPRECATED.
	Please send request renovation_core.utils.recursive_action.recursive_delete"""


@frappe.whitelist()
def get_related_doc_tree(doctype, docname):
    return """ This method has been DEPRECATED.
	Please send request renovation_core.utils.recursive_action.get_related_doc_tree"""
