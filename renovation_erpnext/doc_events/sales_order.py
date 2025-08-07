import frappe
from renovation_erpnext.doc_events.accounts.mode_of_payment_charges import sales_order_handler

def validate(doc, method):
    sales_order_handler(doc, method)