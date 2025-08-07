import frappe


def execute():
    frappe.db.sql("update tabOutlet set outlet_name='All Outlet', name='All Outlet' where outlet_name='All Outlate' ")
    frappe.db.sql("update tabOutlet set parent='All Outlet', parent_outlet='All Outlet' where parent_outlet='All Outlate' ")
