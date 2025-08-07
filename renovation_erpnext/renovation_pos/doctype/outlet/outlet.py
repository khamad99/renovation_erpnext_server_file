# -*- coding: utf-8 -*-
# Copyright (c) 2018, Leam Technology Systems and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import frappe
from frappe.model.document import Document
from frappe.utils.nestedset import NestedSet

class Outlet(NestedSet):
	nsm_parent_field = 'parent_outlet'
	
	def validate(self):
		if frappe.flags.in_install_app:
			return
		self.validate_payment_modes()
		self.validate_pos_counters()
		self.validate_warehouses()
	
	def validate_payment_modes(self):
		"""
			If not default_pos_profile and payments table filled, throw
			if none of the .payments is marked as default, check the first one
		"""
		if not self.default_pos_profile and len(self.payments) == 0:
			frappe.throw("Please mention atleast a single mode of payment to use\
				at this outlet throught the Default POS Profile or Payments table")
		
		if not self.payments or len(self.payments) == 0:
			return
		
		default_count = len(list(filter(lambda x: x.default == 1, self.payments)))
		if default_count == 0:
			self.payments[0].default = 1
		elif default_count > 1:
			frappe.throw("Only a single payment mode can be marked as default")

	def validate_warehouses(self):
		"""
			Similar to validate_payment_modes, mandate mentioning of atleast a single warehouse
		"""
		if not self.default_pos_profile and len(self.warehouses) == 0:
			frappe.throw("Please mention atleast a single warehouse to use\
				at this outlet throught the Default POS Profile or Warehouses table")
		
		if not self.warehouses or len(self.warehouses) == 0:
			return
		
		default_count = len(list(filter(lambda x: x.default == 1, self.warehouses)))
		if default_count == 0:
			self.warehouses[0].default = 1
		elif default_count > 1:
			frappe.throw("Only a single warehouse can be marked as default")
	
	def validate_pos_counters(self):
		pass
	