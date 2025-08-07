# -*- coding: utf-8 -*-
# Copyright (c) 2018, Leam Technology Systems and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import frappe
from frappe.model.document import Document
from frappe.utils import get_datetime

class RenovationReservation(Document):
	
	def validate(self):
	
		if not self.to_date:
			self.to_date = self.from_date
			
		posting_datetime = get_datetime("{0} {1}".format(self.posting_date, self.posting_time))
		from_datetime = get_datetime("{0} {1}".format(self.from_date, self.from_time))
		to_datetime = get_datetime("{0} {1}".format(self.to_date, self.to_time))
		
		# Check if reservation date time < posting date
		if posting_datetime > from_datetime:
			frappe.throw("Posting Date Time should be less than From Date Time of Reservation")
		
		
		if from_datetime > to_datetime:
			frappe.throw("Invalid Reservation time. From comes after To Datetime")
		
		self.validate_reservation()
	
	def validate_reservation(self):
		# validate on submit
		if self.docstatus != 1:
			return
		
		# check if any other doc is submitted in this timeperiod
		rdocs = frappe.db.sql("""
			SELECT name from `tabRenovation Reservation` WHERE
			docstatus = 1
			AND reserved_dt = %(reserved_dt)s
			AND reserved_dn = %(reserved_dn)s
			AND
				timestamp(%(from_date)s, %(from_time)s) <= timestamp(to_date, to_time)
			AND
				timestamp(%(to_date)s, %(to_time)s) >= timestamp(from_date, from_time)
			""",
			{
				"reserved_dt": self.reserved_dt,
				"reserved_dn": self.reserved_dn,
				"from_date": self.from_date,
				"from_time": self.from_time,
				"to_date": self.to_date,
				"to_time": self.to_time,
			})
		
		if rdocs:
			frappe.throw("{dt} {dn} is already reserved on the timeperiod in Reservation {res}".format(dt=self.reserved_dt, dn=self.reserved_dn, res=", ".join([ r[0] for r in rdocs ])))