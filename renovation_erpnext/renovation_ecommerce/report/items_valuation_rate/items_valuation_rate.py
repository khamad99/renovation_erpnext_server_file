# Copyright (c) 2013, Leam Technology Systems and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import frappe
from frappe import _
from renovation_erpnext.utils.item import get_valuation_rate


def execute(filters=None):
	columns = [
		_("Item Code") + ":Link/Item:150",
		_("Item Name") + ":Data:250",
		_("Valuation Rate") + ":Currency:100"
	]
	return columns, get_date(filters)


def get_date(filters):
	new_filters = {}
	if filters:
		new_filters.update(filters)
	if new_filters.get('warehouse'):
		del new_filters['warehouse']
	return [[x.name, x.item_name, x.valuation_rate] for x in get_valuation_rate(new_filters, filters.get('warehouse')).values()]
	
