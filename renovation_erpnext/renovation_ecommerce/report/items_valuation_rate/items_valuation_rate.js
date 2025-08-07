// Copyright (c) 2016, Leam Technology Systems and contributors
// For license information, please see license.txt
/* eslint-disable */

frappe.query_reports["Items Valuation Rate"] = {
	"filters": [
		{
			fieldname:"warehouse", fieldtype: "Link", options: "Warehouse", label: __("Warehouse")
		},
		{
			fieldname:"item_group", fieldtype: "Link", options: "Item Group", label: __("Item Group")
		},
		{
			fieldname:"name", fieldtype: "Link", options: "Item", label: __("Item")
		}
	]
}
