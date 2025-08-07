# -*- coding: utf-8 -*-
# Copyright (c) 2018, Leam Technology Systems and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import frappe
from frappe.model.document import Document

class Wishlist(Document):
	
	def validate(self):
		if not self.user and not self.customer:
			frappe.throw("Either User or Customer is mandatory")