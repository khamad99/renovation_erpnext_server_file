import frappe

@frappe.whitelist()
def get_appointments(filters={}, order_by = "modified desc", limit_start = 0, limit_page_length = 20):
	appointments = frappe.get_list(
		"Renovation Appointment",
		fields=["name", "posting_date", "posting_time", "appointment_date", "appointment_time", "customer", "employee", "status", "docstatus"],
		filters=filters,
		order_by=order_by,
		limit_start=limit_start,
		limit_page_length=limit_page_length
	)
	
	for app in appointments:
		app["items"] = frappe.get_list("Renovation Appointment Item", 
			fields=["idx", "item_code", "duration"],
			filters={"parenttype": "Renovation Appointment", "parent": app.name}
		)
	
	return appointments