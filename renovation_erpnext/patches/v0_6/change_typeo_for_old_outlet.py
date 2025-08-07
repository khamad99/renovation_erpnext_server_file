import frappe


def execute():
    frappe.db.sql("update tabOutlet set old_parent='All Outlet' where old_parent='All Outlate' ")
