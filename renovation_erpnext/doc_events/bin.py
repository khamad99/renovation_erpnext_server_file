import frappe
from renovation_erpnext.renovation_pos.item import item_on_update

def on_change(doc, method):
	item_on_update(doc.item_code, is_stock_update=True)
