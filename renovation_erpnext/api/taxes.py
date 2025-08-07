import frappe
from erpnext.controllers.accounts_controller import get_default_taxes_and_charges as _get_default_taxes_and_charges


@frappe.whitelist(allow_guest=True)
def get_default_taxes_and_charges(*args, **kwargs):
  del kwargs["cmd"]
  return _get_default_taxes_and_charges(*args, **kwargs)