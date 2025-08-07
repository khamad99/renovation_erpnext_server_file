import frappe
from renovation_erpnext.doc_events.stock_ledger_entry import on_stock_update
from frappe.core.doctype.version.version import get_diff

def on_update(doc, method):
	for item_code in get_items(doc):
		on_stock_update(item_code, 0, None, None, 1)
		on_stock_update(item_code, 0, None, None, 1, 'Guest')

def get_items(doc):
	doc.load_doc_before_save()
	version = None
	items = set()
	if doc._doc_before_save:
		version = get_diff(doc._doc_before_save, doc)
	if doc.apply_on=="Item Code":
		items.update([x.item_code for x in doc.get('items', [])])
		if version and version.get('removed'):
			items.update(row[1].item_code for row in version.get('removed') if row[0]=="items")				
	elif doc.apply_on=="Brand":
		brands = set([x.brand for x in doc.get('brands')])
		if version and version.get('removed'):
			brands.update(row[1].brand for row in version.get('removed') if row[0]=="brands")
		return frappe.db.sql_list("SELECT name FROM tabItem WHERE brand IN ('{}')".format("','".join(brands)))
	elif doc.apply_on=="Item Group":
		item_groups = set([x.item_group for x in doc.get('item_groups')])
		if version and version.get('removed'):
			item_groups.update(row[1].item_group for row in version.get('removed') if row[0]=="item_groups")
		for row in item_groups:
			lft, rgt = frappe.get_value('Item Group', row, ['lft', 'rgt'])
			items.update(frappe.db.sql_list("SELECT name FROM tabItem WHERE item_group in (SELECT name FROM `tabItem Group` WHERE lft>={lft} AND rgt <={rgt})".format(lft=lft, rgt=rgt)))
	return items
