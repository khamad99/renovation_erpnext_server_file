# -*- coding: utf-8 -*-
# Copyright (c) 2018, Leam Technology Systems and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import frappe
from frappe.model.document import Document
from renovation_erpnext.utils.taxes import renovation_calculate_taxes_and_totals
from frappe.utils import today, flt
from frappe.model.utils import get_fetch_values
from erpnext.accounts.party import get_due_date
from erpnext.stock.get_item_details import get_item_details
from frappe.model.mapper import get_mapped_doc
from erpnext import get_default_company
from frappe.contacts.doctype.address.address import get_company_address
from frappe import _

from renovation_erpnext.renovation_selling.doctype.sales_voucher_template.sales_voucher_template import apply_invoice_discount
from renovation_erpnext.api.contracts import get_expiry_date


class RenovationContract(Document):
		
	def before_insert(self):
		if self.is_paid_invoice:
			self.is_paid_invoice = None

	def get_feed(self):
		pass
	
	def is_rounded_total_disabled(self):
		if self.meta.get_field("disable_rounded_total"):
			return self.disable_rounded_total
		else:
			return frappe.db.get_single_value("Global Defaults", "disable_rounded_total")
	
	def validate(self):
		self.grand_total = self.total
		if self.write_off_amount and not self.write_off_account:
			frappe.throw(_("Please enter Write Off Account"))
		apply_invoice_discount(self)
		self.set_missing_records()

	def set_missing_records(self):
		for item in self.items or []:
			if not item.start_date and self.posting_date:
				item.start_date = self.posting_date
			if not (item.expiry_unit or item.expiry_value):
				item.expiry_unit, item.expiry_value = frappe.get_value("Item", item.item_code, ['contract_expiry_unit', 'contract_expiry_value'])
			if item.expiry_unit and item.expiry_value:
				item.expiry_date = get_expiry_date(item.expiry_unit, item.expiry_value, item.start_date)
			elif self.expiry_date:
				item.expiry_date = self.expiry_date
			if not item.contract_type:
				item.contract_type = self.contract_type
				
	def calculate_taxes_and_totals(self):
		renovation_calculate_taxes_and_totals(self)

	def on_submit(self):
		self.make_consumable_entry()
		self.make_sales_invoice()

	def cancel_invoice(self, delete=False):
		if self.is_paid_invoice:
			if frappe.db.exists("Sales Invoice", self.is_paid_invoice):
				inovice = frappe.get_doc("Sales Invoice", self.is_paid_invoice)
				if inovice.docstatus == 1:
					inovice.cancel()
				if delete:
					inovice.delete()

	def make_sales_invoice(self):
		sinv = make_invoice(self.name)
		sinv.save()
		sinv.submit()
		frappe.db.set_value("Renovation Contract", self.name, "is_paid_invoice", sinv.name)

	def on_cancel(self):
		self.delete_consumable_entry()
		self.cancel_invoice()

	def on_trash(self):
		self.cancel_invoice(True)
	
	def make_consumable_entry(self):
		# Renovation Contract Consumable Entry
		for item in self.items:
			if item.contract_type != "Consumable Contract":
				continue
			doc = frappe.new_doc("Renovation Contract Consumable Entry")
			doc.contract = self.name
			doc.item_code = item.item_code
			doc.party_type = self.party_type
			doc.party = self.party
			doc.expiry_unit = item.expiry_unit
			doc.expiry_value = item.expiry_value
			doc.expiry_date = item.expiry_date
			doc.start_date = item.start_date
			doc.posting_date = self.posting_date
			doc.qty = item.consumable_qty
			doc.docstatus = 1
			doc.save(ignore_permissions=True)
	
	def delete_consumable_entry(self):
		self.validate_consumable_cancellation()
		for c_entry in frappe.get_list("Renovation Contract Consumable Entry", filters={"contract": self.name}):
			cdoc = frappe.get_doc("Renovation Contract Consumable Entry", c_entry.name)
			cdoc.cancel()
			cdoc.delete()
		
	def validate_consumable_cancellation(self):
		# get total consumption by the customer
		# subtract contribution by this contract
		# if qty < 0
		# 	throw
		for item in self.items:
			if item.contract_type != "Consumable Contract":
				continue
			total_qty = frappe.db.sql("SELECT sum(qty) FROM `tabRenovation Contract Consumable Entry` WHERE item_code=%(item)s and party_type =%(party_type)s and party=%(party)s and docstatus = 1",
			 {"item": item.item_code, "party_type": self.party_type, "party": self.party})[0][0] or 0
			if total_qty - item.qty < 0:
				frappe.throw("Cant cancel Contract since qty was consumed for Item: {Item}. Balance is {balance}".format(Item=item.item_code, balance=total_qty))

@frappe.whitelist()
def make_sales_invoice(contract=None):
	sinv = make_invoice(self.name)
	return sinv.as_dict()


@frappe.whitelist()
def make_invoice(source_name, target_doc=None, ignore_permissions=False):
	def postprocess(source, target):
		set_missing_values(source, target)
		#Get the advance paid Journal Entries in Sales Invoice Advance
		target.set_advances()
		target.apply_discount_on = source.apply_discount_on

	def set_missing_values(source, target):
		target.is_pos = len(source.payments)
		target.title = source.name
		target.write_off_amount = source.write_off_amount
		target.flags.ignore_permissions = True
		target.run_method("set_missing_values")
		target.run_method("set_po_nos")
		target.run_method("calculate_taxes_and_totals")

		target.update(get_company_address(target.company))
		if target.company_address:
			target.update(get_fetch_values("Sales Invoice", 'company_address', target.company_address))

	# def update_item(source, targer, source_name):
	# 	if not targer.renovation_serviced_by:
	# 		item = frappe.get_doc("Item", targer.item_code)
	# 		targer.renovation_serviced_by = item.renovation_service_by
	# 		targer.renovation_commission_rate = item.renovation_commission_rate
	# 		targer.renovation_commission_amount = flt(targer.amount) * flt(targer.renovation_commission_rate) / 100

	doclist = get_mapped_doc("Renovation Contract", source_name, {
		"Renovation Contract": {
			"doctype": "Sales Invoice",
			"field_map": {
				"party": "customer"
			},
			"validation": {
				"docstatus": ["=", 1]
			}
		},
		"Renovation Contract Item": {
			"doctype": "Sales Invoice Item",
			"field_map": {
				"rate": "rate",
				"parent": "renovation_contract",
				"name": "rc_details",
				"commission_rate": "renovation_commission_rate",
				"commission_amount": "renovation_commission_amount",
				"serviced_by": "renovation_serviced_by"
			},
			"condition": lambda doc: doc.qty,
			# "postprocess": update_item
		},
		"Sales Taxes and Charges": {
			"doctype": "Sales Taxes and Charges",
			"add_if_empty": True
		},
		"Sales Invoice Payment": {
			"doctype": "Sales Invoice Payment"
		}
	}, target_doc, postprocess, ignore_permissions=ignore_permissions)

	return doclist
