# -*- coding: utf-8 -*-
# Copyright (c) 2018, Leam Technology Systems and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import frappe
from frappe.model.document import Document
from renovation_erpnext.renovation_services.doctype.renovation_contract.renovation_contract import RenovationContract
from renovation_erpnext.api.contracts import get_expiry_date
from frappe.model.mapper import get_mapped_doc

class RenovationContractTemplate(Document):
	# calculate_totals = RenovationContract.calculate_taxes_and_totals.__func__
	def validate(self):
		# self.calculate_totals()
		self.set_missing_expiry_data()
		
	def set_missing_expiry_data(self):
		for item in self.items or []:
			if not (item.expiry_unit and item.expiry_value) and self.expiry_unit and self.expiry_value:
				item.expiry_unit = self.expiry_unit
				item.expiry_value = self.expiry_value


@frappe.whitelist()
def make_contract(source_name, target_doc=None, ignore_permissions=False):
	posting_date = None
	def update_item(source_doc, target_doc, source_parent):
		global posting_date
		if target_doc.get('posting_date'):
			posting_date = target_doc.get('posting_date')
		if not target_doc.expiry_date:
			if not source_doc.expiry_unit and source_doc.expiry_value:
				source_doc.expiry_unit, source_doc.expiry_value = frappe.db.get_value('Renovation Contract Template', {"name": source_parent}, ['expiry_unit', 'expiry_value'])
			if source_doc.expiry_unit and source_doc.expiry_value:
				expiry_date = get_expiry_date(source_doc.expiry_unit, source_doc.expiry_value, target_doc.get('start_date') or posting_date)
				if expiry_date:
					target_doc.expiry_date = expiry_date

	doclist = get_mapped_doc("Renovation Contract Template", source_name, {
			"Renovation Contract Template": {
				"doctype": "Renovation Contract",
				"postprocess": update_item
			},
			"Renovation Contract Item": {
				"doctype": "Renovation Contract Item",
				"add_if_empty": True,
				"postprocess": update_item
			},
			"Sales Taxes and Charges": {
				"doctype": "Sales Taxes and Charges"
			}
		}, target_doc, ignore_permissions=ignore_permissions)

	return doclist
