import frappe
from frappe import _

def execute():
    app = 'renovation_core'
    if app not in frappe.get_all_apps():
        frappe.throw(_("Install %s app first"%app))
    elif app not in frappe.get_installed_apps():
        from frappe.installer import install_app
        modules = frappe.get_module_list(app)
        for module in modules:
            if frappe.db.exists('Module Def', module):
                frappe.delete_doc('Module Def', module, 1)
        install_app(app)