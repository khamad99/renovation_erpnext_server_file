import frappe
from .fixtures import install_fixtures, set_global_defaults
from renovation_core.renovation_core.doctype.renovation_docfield.renovation_docfield import add_all_reqd_table_fields

def after_install():
	frappe.flags.in_install_app = True
	install_fixtures()
	set_global_defaults()
	add_all_reqd_table_fields()
	disable_description_clean()
	frappe.flags.in_install_app = False


def disable_description_clean():
	st = frappe.get_single('Stock Settings')
	st.set('clean_description_html', 0)
	st.save()
