# Copyright (c) 2019, Leam Technology Systems and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import frappe
from frappe import _
from renovation_core.db.db_query import get_list


def execute(filters=None):
	columns = [
		_("Contract") + ":Link/Renovation Contract:120",
		_("Customer") + ":Link/Customer:120",
		_("Customer Name") + ":Data:120",
		_("Custoemr Mobile No") + ":Data:150",
		_("Employee") + ":Link/Employee:120",
		_("Employee Name") + ":Data:120",
		_("Item Code") + ":Link/Item:120",
		_("Item Name/Service") + ":Data:120",
		_("Qty") + ":Float:90",
		_("Amount") + ":Currency:120",
		_("Commition Rate") + ":Percent:120",
		_("Commition Amount") + ":Currency:120"
	]
	if filters.get('contract'):
		filters['renovation_contract'] = ('!=', "")
		del filters['contract']

	if not filters.get('renovation_serviced_by'):
		filters['renovation_serviced_by'] = ('!=', "")
	if filters.get('from_date') and filters.get('to_date'):
		filters['posting_date'] = ('between', [filters.get('from_date'), filters.get('to_date')])
		del filters['from_date']
		del filters['to_date']
	elif filters.get('from_date'):
		filters['posting_date'] = ('>=', filters.get('from_date'))
		del filters['from_date']
	elif filters.get('to_date'):
		filters['posting_date'] = ('<=', filters.get('to_date'))
		del filters['to_date']
	
	fields = ['`tabSales Invoice Item`.renovation_contract',
	 'customer',
	 'customer_name',
	 '`tabCustomer`.mobile_no',
	 '`tabSales Invoice Item`.renovation_serviced_by',
	 '`tabSales Invoice Item`.renovation_serviced_by',
	 '`tabSales Invoice Item`.renovation_serviced_by_employee_name',
	 '`tabSales Invoice Item`.item_code',
	 '`tabSales Invoice Item`.item_name',
	 '`tabSales Invoice Item`.qty',
	 '`tabSales Invoice Item`.amount',
	 '`tabSales Invoice Item`.renovation_commission_rate',
	 '`tabSales Invoice Item`.renovation_commission_amount',
	 ]
	join_relation = {
		"`tabCustomer`": {
			"parent_field": "name",
			"main_field": "customer"
		}
	}
	data = get_list("Sales Invoice", filters=filters, fields=fields, join_relation=join_relation, limit_page_length=0, as_list=True)
	return columns, data
