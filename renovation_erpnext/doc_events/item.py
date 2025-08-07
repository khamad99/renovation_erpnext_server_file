import frappe
from renovation_erpnext.renovation_pos.item import item_on_update

def validate(doc, method): # invalid doc_event
	pass

def on_update(doc, method):
	# clear cache
	item_on_update(doc)