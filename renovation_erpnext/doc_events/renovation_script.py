import frappe
from renovation_core.utils.meta import clear_meta_cache

def validate(doc, method):
	"""
	Clear docmeta cache
	"""
	if doc.target_dt:
		clear_meta_cache(doc.target_dt)