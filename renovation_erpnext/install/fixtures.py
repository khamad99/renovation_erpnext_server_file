def install_fixtures():
	import frappe
	from frappe import scrub
	# TODO root Outlet entry as in 
	# erpnext/setup/setup_wizard/operations/install_fixtures.py
	records = [
		{"doctype": "Outlet", "outlet_name": "All Outlet", "is_group": 1}
	]

	for r in records:
		doc = frappe.new_doc(r.get("doctype"))
		doc.update(r)

		# ignore mandatory for root
		parent_link_field = ("parent_" + scrub(doc.doctype))
		if doc.meta.get_field(parent_link_field) and not doc.get(parent_link_field):
			doc.flags.ignore_mandatory = True

		try:
			doc.insert(ignore_permissions=True)
		except frappe.DuplicateEntryError as e:
			# pass DuplicateEntryError and continue
			if e.args and e.args[0]==doc.doctype and e.args[1]==doc.name:
				# make sure DuplicateEntryError is for the exact same doc and not a related doc
				pass
			else:
				raise


def set_global_defaults():
	import frappe
	records = {"renovationSidebar": '[{"type": "form", "doctype": "Item"}]'}
	for key, value in records.items():
		frappe.defaults.set_global_default(key, value)
