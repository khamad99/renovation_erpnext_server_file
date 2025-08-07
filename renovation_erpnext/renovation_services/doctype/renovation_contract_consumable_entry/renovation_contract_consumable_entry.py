# -*- coding: utf-8 -*-
# Copyright (c) 2018, Leam Technology Systems and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import frappe
from frappe.model.document import Document
from frappe.utils import getdate, today
from frappe import _
from erpnext.controllers.accounts_controller import AccountsController, set_balance_in_account_currency
from erpnext import get_default_currency, get_default_company
from renovation_erpnext.api.contracts import get_expiry_date


class RenovationContractConsumableEntry(Document):
	company_currency = get_default_currency()
	company = get_default_company()
	get_gl_dict = AccountsController.get_gl_dict
	validate_account_currency = AccountsController.validate_account_currency

	def validate(self):
		self.validate_posting_date()
		self.validate_party()
	
	def before_submit(self):
		self.validate_contract_balance()
		
	def on_submit(self):
		self.make_gl_entry()

	def on_cancel(self):
		self.make_gl_entry()
	
	def validate_posting_date(self):
		if not self.posting_date:
			self.posting_date = today()
		# Offset Expiry date base on Unit and unit value
		if not self.start_date and self.posting_date:
			self.start_date = self.posting_date
		if not (self.expiry_unit or self.expiry_value) and self.item_code:
			self.expiry_unit, self.expiry_value = frappe.get_value("Item", self.item_code, ['contract_expiry_unit', 'contract_expiry_value'])
		if self.expiry_unit and self.expiry_value:
			self.expiry_date = get_expiry_date(self.expiry_unit, self.expiry_value, self.start_date)
		# Validate Date
		if self.expiry_date and getdate(self.expiry_date) < getdate(self.posting_date):
			frappe.throw(_("Expiry date must be greater than posting date"))
		if self.expiry_date and getdate(self.expiry_date) < getdate(self.start_date):
			frappe.throw(_("Expiry date must be greater than start date"))

	def validate_party(self):
		if self.party:
			return
		if not self.contract:
			frappe.throw("Please mention Contract / Party")
		
		self.update(frappe.db.get_value("Renovation Contract", self.contract, fieldname=["party", "party_type"], as_dict=1))
	
	
	def validate_contract_balance(self):
		if self.qty >= 0:
			return
		# to auto fill self.contract while consumption
		from renovation_erpnext.api.contracts import get_balance
		balances = get_balance(party_type=self.party_type, party=self.party, item=self.item_code, date=self.posting_date)
		
		reqd_qty = abs(self.qty or 0)
		
		if self.contract:
			fn = lambda i: i.contract == self.contract
		else:
			fn = lambda i: i.balance_qty >= reqd_qty
		
		balance_details = next(iter(filter(fn, balances)), None)
		
		if not balance_details: # true when self.contract isnt specified and qty not found for any
			frappe.throw("Unable to find a contract with balance on the given posting date")
		
		self.contract = balance_details.contract
		if balance_details.balance_qty < reqd_qty:
			frappe.throw("Contract {} doesnt have enough balance qty. Available is {}".format(self.contract, balance_details.balance_qty))

	def make_gl_entry(self):
		if not (self.commission_amount or self.serviced_by):
			return
		from erpnext.accounts.general_ledger import make_gl_entries
		hr_settings = frappe.get_single("HR Settings")
		if not hr_settings.get('commission_expense_account'):
			frappe.throw("Please define Commission Expense Account in HR Settings")
		if not hr_settings.get('commission_payable_account'):
			frappe.throw("Please define Sales Commission Payable Account in HR Settings")
		cost_center = hr_settings.commission_cost_center
		
		gl_entries = []
		remarks = "Sales Commission for {emp} for Services in Renovation Contract Consumable Entry {name}".format(emp=self.serviced_by, name=self.name)

		gl_entries.append(
			self.get_gl_dict({
				"account": hr_settings.commission_payable_account,
				"party_type": "Employee",
				"party": self.serviced_by,
				"credit": self.commission_amount,
				"against": hr_settings.commission_expense_account,
				"remarks": remarks
			})
		)
		
		gl_entries.append(
			self.get_gl_dict({
				"account": hr_settings.commission_expense_account,
				"debit": self.commission_amount,
				"against": self.serviced_by,
				"remarks": remarks,
				"cost_center": cost_center or val['cost_center']
			})
		)
		make_gl_entries(gl_entries, cancel=(self.docstatus == 2), merge_entries=False)
