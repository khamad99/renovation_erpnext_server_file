# -*- coding: utf-8 -*-
# Copyright (c) 2018, Leam Technology Systems and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import frappe
from frappe.model.document import Document
from erpnext.utilities.transaction_base import TransactionBase
from frappe.utils import get_datetime, DATE_FORMAT, TIME_FORMAT, add_to_date
import datetime
from six import string_types
import json
from frappe import _


class RenovationAppointment(TransactionBase):
	def validate(self):
		self.validate_posting_time()

		if self.docstatus == 0:
			self.update_durations()
			self.update_employees()
		elif self.docstatus == 1 and len(self.update_employees()) == 0:
			frappe.throw("Please assign an Employee")
		self.set_missing_start_time_and_emp()

	def set_missing_start_time_and_emp(self):
		self.appointment_time = self.appointment_time or \
			reduce(lambda a,b:
				a if a < b.start_time
				else b.start_time,
				self.items, "23:59")
		
		for item in self.items:
			if not item.start_time:
				item.start_time = self.appointment_time
			if self.employee and not item.employee:
				item.employee = self.employee

	def on_submit(self):
		self.make_reservation()

	def on_cancel(self):
		# delete reservations
		frappe.db.sql("""
			DELETE FROM `tabRenovation Reservation` WHERE parent = %(dn)s AND parenttype = %(dt)s
		""", {"dn": self.name, "dt": self.doctype})

	def make_reservation(self):
		for item in self.items:
			res=frappe.new_doc("Renovation Reservation")
			res.update({
				'parent': self.name,
				'parenttype': self.doctype,
				'posting_date': self.posting_date,
				'posting_time': self.posting_time,
				'reserved_by_dt': "Customer",
				'reserved_by_dn': self.customer,
				'reserved_dt': "Employee",
				'reserved_dn': item.employee,
				'from_date': self.appointment_date,
				'from_time': item.start_time
			})
			from_dt=get_datetime("{0} {1}".format(self.appointment_date, item.start_time))
			to_dt=from_dt + datetime.timedelta(minutes = item.duration or 0) 
			res.to_date=to_dt.strftime(DATE_FORMAT)
			res.to_time=to_dt.strftime(TIME_FORMAT)
			res.insert()
			res.submit()


	def update_durations(self):
		for child in self.items:
			child.duration = child.duration or frappe.get_value(
			    "Item", child.item_code, "renovation_service_duration")

	def update_employees(self):
		employees=set()
		if self.employee:
			employees.add(self.employee)

		for child in self.items:
			if child.employee:
				employees.add(child.employee)
			elif len(employees) > 0:
				child.employee=next(iter(employees))

		return employees


@frappe.whitelist()
def updateAppointment(name, new_doc):
	if not frappe.db.exists("Renovation Appointment", name):
		frappe.throw(_("Didn't find Renovation Appointment {}".format(name)))
	
	doc = frappe.get_doc("Renovation Appointment", name)
	doc_dict = doc.as_dict()
	del doc_dict['name']
	del doc_dict['docstatus']
	if isinstance(new_doc, string_types):
		new_doc = json.loads(new_doc)
	if isinstance(new_doc, RenovationAppointment):
		new_doc_obj = new_doc
	else:
		new_doc_obj = frappe.new_doc('Renovation Appointment')
		new_doc_obj.update(doc_dict)
		new_doc_obj.update(new_doc)
	new_doc_obj.set('amended_from', doc.name)
	try:
		if doc.docstatus == 1:
			doc.cancel()
		new_doc_obj.save()
		new_doc_obj.submit()
		return new_doc_obj.as_dict()
	except Exception as e:
		frappe.log_error(e, 'Renovation Appointment update Error')
		return e


@frappe.whitelist()
def deleteAppointment(name):
	if not frappe.db.exists("Renovation Appointment", name):
		return(_("Didn't find Renovation Appointment {}".format(name)))
	doc = frappe.get_doc("Renovation Appointment", name)
	if doc.docstatus == 1:
		doc.cancel()
	amended_from = doc.amended_from or ""
	doc.delete()
	if amended_from:
		deleteAppointment(amended_from)
	
	return True