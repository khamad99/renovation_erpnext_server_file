# -*- coding: utf-8 -*-
# Copyright (c) 2018, Leam Technology Systems and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import frappe
from frappe.model.document import Document
from erpnext.accounts.utils import get_balance_on
from frappe.utils import nowdate, flt, getdate, cstr, add_days
from frappe import _
from erpnext.stock.utils import get_stock_balance

class OpeningClosing(Document):
	ragular_doc_for_stock = ["Sales Invoice", "Delivery Note"]
	"""
	a submitted doc = Opened & Closed doc
	"""
	def validate(self):
		self.validate_outlet()
		self.last_closing = frappe._dict()
		self.validate_closing_date()
		self.load_last_closing()
		self.validate_payment_modes()
		self.validate_warehouses()
		self.update_accounts_children()
		self.update_stocks_children()

	def load_last_closing(self):
		sql = frappe.db.sql("""select name from `tab{}` where date(closing_date) < date('{}')
		 and docstatus=1 and outlet='{}'""".format(self.doctype, self.opening_date, self.outlet))
		if sql:
			self.last_closing = frappe.get_doc(self.doctype, sql[0][0])
			self.last_closing.accounts_dict = {}
			self.last_closing.stocks_dict = {}
			for account in self.last_closing.accounts:
				self.last_closing.accounts_dict[account.mode_of_payment] = account
			for stock in self.last_closing.stocks:
				self.last_closing.stocks_dict[cstr(stock.warehouse)+cstr(stock.item_code)] = stock

	def validate_closing_date(self):
		if self.closing_date and self.closing_date < self.opening_date:
			frappe.throw(_("Closing Date should be opening Date or After"))
		sql = """select name from `tabOpening Closing`
		 where name !='{name}' and outlet= '{out}' and docstatus != 2 
		 and (date('{opd}') between date(opening_date) and date(closing_date)
		 or date('{cld}') between date(opening_date) and date(closing_date))""".format(opd=self.opening_date,
		  cld=self.closing_date or self.opening_date, name=self.name, out= self.outlet)
		exists = frappe.db.sql(sql)
		if exists:
			frappe.throw(_("This Entry Overleping {}".format(','.join([x[0] for x in exists]))))
		
	def before_submit(self):
		self.fetch_opening_balance()
		self.status = "Open"
	
	def on_cancel(self):
		self.make_gl_entries()
	
	def update_accounts_children(self):
		for account in self.accounts:
			if not account.account:
				account.set('account', self.outlet_account)
			if self.last_closing and self.last_closing.accounts_dict.get(account.mode_of_payment):
				if not account.last_closing_amount:
					account.set('last_closing_amount', self.last_closing.accounts_dict.get(account.mode_of_payment).closing_amount)
			self.set_amount_transacted_after_last_closing(account, self.last_closing.get('closing_date') or add_days(self.opening_date, -1))
			if self.closing_date:
				closing_balance = get_balance_on(account.account, date=self.closing_date, company=self.company)
				account.set('closing_difference', flt(account.closing_amount) - flt(closing_balance))
				self.set_total_for_account(account)

	def set_amount_transacted_after_last_closing(self, account, date):
		balance = get_balance_on(account.account, date=date, company=self.company)
		account.set('amount_transacted_after_last_closing', flt(balance) - flt(account.last_closing_amount))
		account.set('opening_difference', flt(account.opening_amount) - flt(balance))

	def set_total_for_account(self, account):
		data = {
			"total_sales":0.0,
			"other_deposits":0.0,
			"total_expenses":0.0,
			"other_withdrawals":0.0
		}
		ledgers = frappe.db.sql("""select credit, debit, account, against, voucher_type, against_voucher_type, party_type, party
		from `tabGL Entry` where date(posting_date) between date('{0}') and date('{1}') and docstatus=1
		 and account='{2}'""" .format(self.opening_date, self.closing_date, account.account), as_dict=True)
		for ledger in ledgers:
			if ledger.debit > 0:
				if ledger.voucher_type == "Sales Invoice" or ledger.against_voucher_type =="Sales Invoice":
					data['total_sales'] += flt(ledger.debit)
				else:
					data['other_deposits'] += flt(ledger.debit)
			elif ledger.credit > 0:
				if ledger.voucher_type == "Expense Entry":
					data['total_expenses'] += flt(ledger.credit)
				else:
					data['other_withdrawals'] += flt(ledger.credit)
		for k, v in data.items():
			account.set(k, v)

	def update_stocks_children(self):
		for stock in self.stocks:
			if self.last_closing and self.last_closing.stocks_dict.get(cstr(stock.warehouse)+cstr(stock.item_code)):
				if not stock.last_closing_qty:
					stock.set('last_closing_qty', self.last_closing.stocks_dict.get(cstr(stock.warehouse)+cstr(stock.item_code)).closing_qty)
			self.set_stock_transacted_after_last_closing(stock, self.opening_date)
			if self.closing_date:
				closing_balance = get_stock_balance(stock.item_code, stock.warehouse or self.default_warehouse, self.closing_date, '23:59:59.999999')
				stock.set('closing_difference', flt(stock.closing_qty) - flt(closing_balance))
				self.set_total_for_stock_item(stock, self.opening_date, self.closing_date)
	
	def set_total_for_stock_item(self, stock, open_date, close_date):
		conditions = " and date(posting_date) between date('{}') and date('{}')".format(open_date, close_date)
		conditions += " and item_code = '{}'".format(stock.item_code)
		conditions += " and warehouse = '{}'".format(stock.warehouse or self.default_warehouse)
		# frappe.throw(conditions)
		rows = frappe.db.sql("""select * from `tabStock Ledger Entry`
		where ifnull(is_cancelled, 'No')='No'
		{conditions} order by posting_date desc, name desc""".format(conditions=conditions), as_dict=1)
		data = {
			"total_qty_sold":0.0,
			"other_qty_issues":0.0,
			"total_qty_received":0.0,
			"other_qty_receipts":0.0
		}
		for d in rows:
			if d.actual_qty > 0:
				if d.voucher_type in self.ragular_doc_for_stock:
					data['total_qty_received'] += flt(d.actual_qty)
				else:
					data['other_qty_receipts'] += flt(d.actual_qty)
			else:
				if d.voucher_type in self.ragular_doc_for_stock:
					data['total_qty_sold'] += flt(d.actual_qty)
				else:
					data['other_qty_issues'] += flt(d.actual_qty)
		for k, v in data.items():
			stock.set(k, abs(v))
				
	def set_stock_transacted_after_last_closing(self, stock, date):
		balance = get_stock_balance(stock.item_code, stock.warehouse or self.default_warehouse, date, '00:00:00')
		stock.set('qty_transacted_after_last_closing', flt(balance) - flt(stock.last_closing_qty))
		stock.set('opening_difference', flt(stock.opening_qty) - flt(balance))


	def close_period(self, closing_amount, date=None, time=None):
		if self.docstatus != 1:
			frappe.throw("Only opened periods can be closed")
		
		if date:
			self.closing_date = date
		elif not self.closing_date:
			self.closing_date = nowdate()

		closing_amount = flt(closing_amount)
		self.validate_closing_date()
		
		expected_amount = self.get_outlet_balance(date)
		difference = closing_amount - expected_amount
		# update values, reload
		frappe.db.set_value(self.doctype, self.name, {
			"closing_date": date,
			"expected_closing_amount": expected_amount,
			"closing_amount": closing_amount,
			"closing_difference": difference,
			"status": "Balanced" if difference == 0 else "Unbalanced"
		}, None)
		self.reload()
		self.make_gl_entries()
		
	
	def make_gl_entries(self):
		
		if self.closing_difference == 0:
			return
		
		def get_gl_dict(args):
			d = frappe._dict({
				"company": self.company,
				"posting_date": self.closing_date,
				"voucher_type": self.doctype,
				"voucher_no": self.name				
			})
			d.update(args or {})
			return d
		
		# credit difference to outlet cash account
		gl_entries = []
		gl_entries.append(get_gl_dict({
			"account": self.outlet_account,
			"against": self.outlet_reconcile_expense_account,
			"credit": self.closing_difference
		}))
		gl_entries.append(get_gl_dict({
			"account": self.outlet_reconcile_expense_account,
			"against": self.outlet_account,
			"debit": self.closing_difference,
			"cost_center": self.cost_center
		}))

		from erpnext.accounts.general_ledger import make_gl_entries
		make_gl_entries(gl_entries, cancel=(self.docstatus == 2),
		update_outstanding='Yes', merge_entries=False)

	def validate_outlet(self):
		if not self.outlet:
			frappe.throw("Outlet is mandatory")
		outlet = frappe.db.get_value("Outlet", self.outlet, fieldname=["is_group", "cash_account", "reconcile_expense_account", "cost_center"], as_dict=1)
		
		if outlet.is_group:
			frappe.throw("Please select a non-group outlet")
		if not outlet.cash_account:
			frappe.throw("Please define Account in Outlet: {}".format(self.outlet))
		if not outlet.reconcile_expense_account:
			frappe.throw("Please define Cash Over / Shortage Account for the outlet: {}".format(self.outlet))
		if not outlet.cost_center:
			frappe.throw("Please define Cost Center in Outlet: {}".format(self.outlet))
		
		self.outlet_account = outlet.cash_account
		self.outlet_reconcile_expense_account = outlet.reconcile_expense_account
		self.cost_center = outlet.cost_center
	
	def validate_child(self, field, child_table, child_field):
		if not self.get(child_table):
			return
		childrens = []
		additinal_conditions = ''
		if self.get(child_field):
			for c in self.get(child_field):
				childrens.append(c.get(field))
		if childrens:
			additinal_conditions += " and {} in ('{}')".format(field, "', '".join(childrens))
		else:
			return
		exists = frappe.db.sql(""" select oc.name, {field} from `tab{child_table}` as occ
		join `tabOpening Closing` as oc on occ.parent = oc.name
		where oc.docstatus=0 and outlet = '{out}' and oc.name !='{name}'
		 and (date(opening_date) between date('{opd}') and date('{cld}')
		 or date(closing_date) between date('{opd}') and date('{cld}')) {add_con}"""
		 .format(field=field, child_table=child_table, opd=self.opening_date, cld=self.closing_date or self.opening_date,
		  name=self.name, out=self.outlet, add_con=additinal_conditions))
		if exists:
			label = "Mode of Payment" if child_field=="accounts" else "Warehouse"
			oc , childnames = [], []
			for x in exists:
				oc.append(x[0])
				childnames.append(x[1])
			frappe.throw("{}: {} is currently open in {}".format(label, ', '.join(set(childnames)), ', '.join(set(oc))))
	
	def validate_payment_modes(self):
		self.validate_child('mode_of_payment', 'Opening Closing Account', 'accounts')

	def validate_warehouses(self):
		self.validate_child('warehouse', 'Opening Closing Stock', 'stocks')

	def fetch_opening_balance(self):
		self.opening_amount = self.get_outlet_balance(self.opening_date)
	
	def get_outlet_balance(self, date):
		return get_balance_on(self.outlet_account, date=date, company=self.company)

	def get_all_mop(self):
		if not self.outlet:
			frappe.throw(_("Please Specify Outlet"))
		existings_mops = [ac.mode_of_payment for ac in self.get('accounts', [])]
		outlet = frappe.get_doc('Outlet', self.outlet)
		accounts = self.as_dict().get('accounts', [])
		new_on = False
		for acc in outlet.get('payments', []):
			if acc.mode_of_payment not in existings_mops:
				new_on = True
				accounts.append({
					"mode_of_payment": acc.mode_of_payment
				})
		if new_on:
			self.set('accounts', accounts)
