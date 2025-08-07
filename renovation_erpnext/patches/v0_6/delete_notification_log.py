import frappe

def execute():
  if frappe.db.exists("DocType", "Notification Log"):
    frappe.delete_doc("DocType", "Notification Log")