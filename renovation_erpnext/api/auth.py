import frappe

def generate_sms_pin():
	""" This method has been DEPRECATED.
	Please send request renovation_core.utils.auth.generate_sms_pin"""

def verify_sms_pin():
	""" This method has been DEPRECATED.
	Please send request renovation_core.utils.auth.verify_sms_pin"""

def get_linked_user(mobile_no):
	""" This method has been DEPRECATED.
	Please send request renovation_core.utils.auth.get_linked_user"""

def get_pin(length = 6):
	""" This method has been DEPRECATED.
	Please send request renovation_core.utils.auth.get_pin"""

@frappe.whitelist(allow_guest=True)
def pin_login(user, pin, device=None):
	""" This method has been DEPRECATED.
	Please send request renovation_core.utils.auth.pin_login"""
