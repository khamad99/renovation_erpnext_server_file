import re

import frappe
from renovation_erpnext.utils.item import get_valuation_rate
# api generals are handled here
# this file will be the interface to the frappe system
# if frappe system was to make changes in the future, we will have to update it here only

@frappe.whitelist(allow_guest=True)
def handler():
	return """ This method has been DEPRECATED.
	Please send request renovation_core.handler.handler"""