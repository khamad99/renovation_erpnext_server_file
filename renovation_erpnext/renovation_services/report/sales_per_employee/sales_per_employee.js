// Copyright (c) 2016, Leam Technology Systems and contributors
// For license information, please see license.txt
/* eslint-disable */

frappe.query_reports["Sales Per Employee"] = {
	"filters": [
		{
			fieldname: "company", fieldtype: "Link", options: "Company", label: __("Company"), default: frappe.defaults.get_default('company')
		},
		{
			fieldname: "from_date", fieldtype: "Date", label: __("From Date"), default: frappe.datetime.month_start()
		},
		{
			fieldname: "to_date", fieldtype: "Date", label: __("To Date"), default: frappe.datetime.month_end()
		},
		{
			fieldname: "renovation_contract", fieldtype: "Link", options: "Renovation Contract", label: __("Contract")
		},
		{
			fieldname: "renovation_serviced_by", fieldtype: "Link", options: "Employee", label: __("Service By")
		},
		{
			fieldname: "item_code", fieldtype: "Link", options: "Item", label: __("Service")
		},
		{
			fieldname: "contract", fieldtype: "Check", label: __("Contract"), default: 1
		}
	]
}
