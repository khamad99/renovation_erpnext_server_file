# Copyright (c) 2013, Leam Technology Systems and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import frappe
from frappe import _

def execute(filters=None):
	validate_filters(filters)

	columns, data = get_columns(filters), get_data(filters)
	return columns, data

def validate_filters(filters):
	if not filters.get('company'):
		frappe.throw(_('{0} is mandatory').format(_('Company')))

	if filters.from_date > filters.to_date:
		frappe.throw(_("From Date must be before To Date"))

def get_columns(filters):
	"""
	if summary:
		Employee, Totat Invoiced Amount, Avg Commission Rate, Commission
	else:
		Posting Date, Employee, Service, Invoiced Amount, Commission Rate, Commission, Invoice No
	"""
	if filters.get("summary_report"):
		return [
			_("Employee") + ":Link/Employee:160",
			_("Employee Name") + ":Data:160",
			_("Total Invoiced Amount") + ":Currency:160",
			_("Avg Commission Rate") + ":Percent:100",
			_("Commission") + ":Currency:100"
		]
	else:
		return [
			_("Posting Date") + ":Date:90",
			_("Employee") + ":Link/Employee:160",
			_("Employee Name") + ":Data:160",
			_("Service") + ":Link/Item:160",
			_("Invoiced Amount") + ":Currency:160",
			_("Commission Rate") + ":Percent:100",
			_("Commission") + ":Currency:160",
			_("Invoice") + ":Link/Sales Invoice:130",
			_("Customer") + ":Link/Customer:160",
		]

def get_data(filters):
	items = get_invoice_items(filters)
	rows = []
	if filters.get("summary_report"):
		for i in items:
			rows.append([
				i.renovation_serviced_by,
				i.employee_name,
				i.net_amount,
				i.renovation_commission_rate,
				i.renovation_commission_amount
			])
	else:
		for i in items:
			rows.append([
				i.posting_date,
				i.renovation_serviced_by,
				i.employee_name,
				i.item_code,
				i.net_amount,
				i.renovation_commission_rate,
				i.renovation_commission_amount,
				i.name,
				i.customer
			])
	frappe.log(rows)
	return rows

def get_invoice_items(filters):
	projection = """
		sum(net_amount) as net_amount,
		avg(renovation_commission_rate) as renovation_commission_rate,
		sum(renovation_commission_amount) as renovation_commission_amount,
		renovation_serviced_by, emp.employee_name
	""" if filters.get("summary_report") else """
		invoice.name,
		invoice.posting_date,
		item_code, net_amount, emp.employee_name,
		renovation_serviced_by, renovation_commission_rate, renovation_commission_amount, invoice.customer
	"""
	
	group_by = "renovation_serviced_by" if filters.get("summary_report") else "renovation_serviced_by, item_code"
	
	return frappe.db.sql("""
		select
			{projection}
		from `tabSales Invoice Item` AS item
			JOIN `tabSales Invoice` AS invoice ON item.parent = invoice.name
			JOIN `tabEmployee` AS emp ON item.renovation_serviced_by = emp.name
		where
			invoice.company=%(company)s
			{conditions}
		group by {group_by}
		""".format(projection=projection, conditions=get_conditions(filters), group_by=group_by), filters, as_dict=1)

def get_conditions(filters):
	conditions = []
	if filters.get("employee"):
		conditions.append("renovation_serviced_by=%(employee)s")
	else:
		conditions.append("renovation_serviced_by is not null")
	
	conditions.append("invoice.posting_date >= %(from_date)s")
	conditions.append("invoice.posting_date <= %(to_date)s")
	
	return "and {}".format(" and ".join(conditions)) if conditions else ""