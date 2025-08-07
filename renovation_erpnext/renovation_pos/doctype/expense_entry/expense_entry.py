# -*- coding: utf-8 -*-
# Copyright (c) 2018, Leam Technology Systems and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import frappe
from frappe.model.document import Document
from erpnext.setup.utils import get_exchange_rate
from erpnext.controllers.accounts_controller import AccountsController
from frappe.utils import flt
from erpnext import get_company_currency, get_default_cost_center
from frappe import _


class ExpenseEntry(AccountsController):
	
	def validate(self):
		self.set_conversion_rate()
		self.validate_credit_acc()
		self.calculate_totals()
		
	def on_submit(self):
		self.make_gl_entries()
	
	def on_cancel(self):
		self.make_gl_entries()
	
	def make_gl_entries(self):
		gl_entries = []
		
		cost_center = get_default_cost_center(self.company)
		
		expense_accounts = []
		for expense_doc in self.expenses:
			if not expense_doc.expense_account:
				frappe.throw(_("Account Mandatory for row {}".format(expense_doc.idx)))
			expense_accounts.append(expense_doc.expense_account)
			gl_entries.append(
				self.get_gl_dict({
					"account": expense_doc.expense_account,
					"against": self.credit_account,
					"debit": expense_doc.base_amount,
					"cost_center": cost_center
				})
			)
		
		gl_entries.append(
			self.get_gl_dict({
				"account": self.credit_account,
				"against": ",".join(expense_accounts),
				"credit": self.base_total_expense,
				"cost_center": cost_center
			})
		)
		
		from erpnext.accounts.general_ledger import make_gl_entries
		make_gl_entries(gl_entries, cancel=(self.docstatus == 2),
		update_outstanding='Yes', merge_entries=False)
		
	
	def calculate_totals(self):
		total = 0
		for doc in self.expenses:
			total += doc.amount
			doc.base_amount = flt(doc.amount * self.conversion_rate, self.precision("base_amount", doc))
		self.total_expense = flt(total, self.precision("total_expense"))
		self.base_total_expense = flt(total * self.conversion_rate, self.precision("base_total_expense"))
	
	def validate_credit_acc(self):
		if self.credit_from == "Outlet":
			if not self.credit_outlet:
				frappe.throw("Outlet is mandatory")
			outlet_acc = frappe.get_value("Outlet", self.credit_outlet, "cash_account")
			if not outlet_acc:
				frappe.throw("Please define account for {}".format(self.credit_outlet))
			self.credit_account = outlet_acc
		elif self.credit_from == "Account":
			if not self.credit_account:
				frappe.throw("Account is mandatory")
		
	def set_conversion_rate(self):
		self.conversion_rate = get_exchange_rate(self.currency, get_company_currency(self.company), self.posting_date)


@frappe.whitelist()
def get_expense_type_account(expense_type, company):
	account = frappe.db.get_value("Expense Type Account",
		{"parent": expense_type, "company": company}, "default_account")
	if not account:
		frappe.throw(_("Please set default account in Expense Claim Type {0}")
			.format(expense_type))
	
	return {
		"account": account
	}