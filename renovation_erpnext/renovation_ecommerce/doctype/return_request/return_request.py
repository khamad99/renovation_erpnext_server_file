# -*- coding: utf-8 -*-
# Copyright (c) 2018, Leam Technology Systems and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import frappe
from frappe.model.document import Document

class ReturnRequest(Document):
	
	def validate(self):
		self.validate_reference()
		self.validate_customer()
		self.validate_items()
	
	def validate_reference(self):
		if not self.reference_doctype:
			frappe.throw("Reference Type is mandatory")
		
		if not self.reference_name:
			frappe.throw("Reference Name is mandatory")
		
		self.ref_doc = frappe.get_doc(self.reference_doctype, self.reference_name)
		if not self.ref_doc:
			frappe.throw("Invalid Reference Doc")
		
		if self.ref_doc.docstatus != 1:
			frappe.throw("Reference doc is not submitted")

	def validate_customer(self):
		if self.customer != self.ref_doc.customer:
			frappe.throw("The Order / Invoice doesnt belong to this customer")
	
	def validate_items(self):
		if len(self.items) <= 0:
			frappe.throw("Items are mandatory")
		
		for item in self.items:
			_match = filter(lambda x: x.item_code == item.item_code, self.ref_doc.items)
			if len(_match) == 0:
				frappe.throw("{dt}: {dn} does not contain Item: {item}"
					.format(dt=self.reference_doctype, dn=self.reference_name, item=item.item_code))
			
			allowed_qty = sum([x.qty for x in _match])
			if item.qty > allowed_qty:
				frappe.throw("Cant return more than bought for Item: {item}. Order Qty: {order} Returning Qty: {ret}"
					.format(item=item.item_code, order=allowed_qty, ret=item.qty))