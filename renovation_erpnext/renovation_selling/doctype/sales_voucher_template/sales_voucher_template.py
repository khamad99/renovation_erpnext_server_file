# -*- coding: utf-8 -*-
# Copyright (c) 2019, Leam Technology Systems and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import frappe
from frappe.model.document import Document
from frappe.utils import flt, cint, cstr

class SalesVoucherTemplate(Document):
	pass

def apply_invoice_discount(invoice):
	make_discount_charges(invoice)


def make_discount_charges(doc):

	if not doc.net_total:
		doc.calculate_taxes_and_totals()
	
	numTaxesDocs = len(doc.get("taxes") or [])
	total = doc.net_total
	vouchers = doc.get("sales_vouchers") or []
	validate_vouchers(doc)
	remove_existing_voucher_charges(doc)
	doc.taxes = doc.get("taxes", [])
	"""
	- Remove existing charges (take note about related tax rows with Prev Row Total)
	- Have to insert at start of taxes
	- All apply_on Net Total would become apply_on Prev. Row Total (with ref = last tax row of voucher discs)
	- calc
	TODO: While removing or adding row, exiting On Prev Row Total / Amount idx have to be updated
	"""

	insertIndex = 0
	total_voucher_discounts = 0
	for v in vouchers:
		discount_amount = 0
		if v.discount_type == "Amount":
			discount_amount = v.discount_amount
		elif v.discount_type == "Percentage":
			discount_amount = flt(flt(total) * flt(v.discount_percentage) / 100, 2)
		
		total -= discount_amount
		charge_doc = get_voucher_charge_doc(doc, v, discount_amount)
		
		charge_doc.idx = insertIndex + 1 # one indexed
		v.discount_amount = discount_amount
		total_voucher_discounts += discount_amount
		doc.taxes.insert(insertIndex, charge_doc)
		insertIndex = insertIndex + 1
	
	"""
	Inserted discount rows at the start of the .taxes array
	make the rest of the taxes follow
	"""
	if insertIndex > 0 and insertIndex < len(doc.taxes):
		for tIdx in range(insertIndex, len(doc.taxes)):
			t = doc.taxes[tIdx]
			t.idx = tIdx + 1 # one-indexed
			if t.charge_type == "On Net Total":
				t.charge_type = "On Previous Row Total"
				t.row_id = cstr(insertIndex)

	doc.total_voucher_discounts = flt(total_voucher_discounts, 2)
	
	if insertIndex > 0 or numTaxesDocs != len(doc.get("taxes") or []):
		# calculate only if there was a change
		doc.calculate_taxes_and_totals()

def validate_vouchers(doc):
	for v in doc.get("sales_vouchers") or []:
		voucher_template = v.sales_voucher
		type, amount, account, cost_center = frappe.db.get_value("Sales Voucher Template", voucher_template,
			fieldname=["discount_type", "discount_amount", "account", "cost_center"])

		if not account or not cost_center:
			frappe.throw("Please fill Account and Cost Center in Sales Voucher Template {}".format(voucher_template))

		if not v.account:
			v.account = account
		if not v.cost_center:
			v.cost_center = cost_center

		if not v.discount_type:
			v.discount_type = type
		if v.discount_type == "Percentage":
			if not v.discount_percentage:
				v.discount_percentage = amount
		elif not v.discount_amount:
			v.discount_amount = amount

def remove_existing_voucher_charges(doc):
	taxes = doc.get("taxes", [])
	if len(taxes) == 0:
		return
	
	# get existing ids
	existing_idx = [t.idx for t in taxes if is_voucher_charge(t)]

	# delete existings
	taxes[:] = [t for t in taxes if not is_voucher_charge(t)]
	for tax in taxes:
		if tax.get("charge_type") == "On Previous Row Total" and cint(tax.row_id) in existing_idx:
			tax.charge_type = "On Net Total"
			tax.row_id = None

def get_voucher_charge_doc(doc, voucher, amount):
	return frappe.get_doc({
		"doctype": "Sales Taxes and Charges",
		"parenttype": doc.doctype,
		"parentfield": "taxes",
		"parent": doc.name,
		"ref_data": get_ref_data(voucher),
		"charge_type": "Actual",
		"cost_center": voucher.get("cost_center"),
		"tax_amount": -1 * amount,
		"account_head": voucher.account,
		"description": u"Discounts from {}".format(voucher.sales_voucher)
	})

def is_voucher_charge(tax_row):
	return "sales-voucher" in (tax_row.get("ref_data", "") or "")

def get_ref_data(voucher):
	return "sales-voucher-{}".format(voucher.sales_voucher)