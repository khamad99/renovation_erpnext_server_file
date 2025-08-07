import frappe
from frappe.utils import flt
from renovation_erpnext.doc_events.accounts.mode_of_payment_charges import sales_invoice_handler
from renovation_erpnext.renovation_selling.doctype.sales_voucher_template.sales_voucher_template import apply_invoice_discount

def validate(doc, method):
	apply_invoice_discount(doc)
	sales_commission_calculate(doc)
	sales_invoice_handler(doc, method)

def on_submit(doc, method):
	sales_commission_invoice_on_submit(doc)
	

def sales_commission_calculate(doc):
	for invoiceItem in doc.items:
		# commission only if it is serviced by someone
		if not invoiceItem.renovation_serviced_by:
			continue
		if not invoiceItem.get("renovation_serviced_by_employee_name"):
			invoiceItem.renovation_serviced_by_employee_name = frappe.db.get_value("Employee", invoiceItem.renovation_serviced_by, "employee_name")
		if not invoiceItem.renovation_commission_rate or invoiceItem.renovation_commission_rate <= 0:
			# fetch rate from Item if not given
			invoiceItem.renovation_commission_rate = frappe.get_value("Item", invoiceItem.item_code, "renovation_commission_rate")
		invoiceItem.renovation_commission_amount = invoiceItem.amount * invoiceItem.renovation_commission_rate / 100
	
def sales_commission_invoice_on_submit(doc):
	"""
	Make a GL Entry: Payable -> Debtors
	"""
	commission_dict = frappe._dict()
	for invoiceItem in doc.items:
		if not invoiceItem.renovation_serviced_by:
			continue
		if not commission_dict.get(invoiceItem.renovation_serviced_by):
			commission_dict[invoiceItem.renovation_serviced_by] = frappe._dict({"amt": 0.0, "cost_center": invoiceItem.cost_center})
		commission_dict[invoiceItem.renovation_serviced_by].amt +=  invoiceItem.renovation_commission_amount * doc.conversion_rate
	
	if not len(commission_dict.keys()) or sum(map(lambda x: x.amt or 0, commission_dict.values())) <= 0:
		return
	
	hr_settings = frappe.get_single("HR Settings")
	if not hr_settings.get('commission_expense_account'):
		frappe.throw("Please define Commission Expense Account in HR Settings")
	if not hr_settings.get('commission_payable_account'):
		frappe.throw("Please define Sales Commission Payable Account in HR Settings")
	cost_center = hr_settings.commission_cost_center
	
	gl_entries = []
	for emp, val in commission_dict.items():
		if val.amt <= 0:
			continue
		remarks = "Sales Commission for {emp} for Services in Invoice {inv}".format(emp=emp, inv=doc.name)
		gl_entries.append(
			doc.get_gl_dict({
				"account": hr_settings.commission_payable_account,
				"party_type": "Employee",
				"party": emp,
				"credit": val.amt,
				"against": hr_settings.commission_expense_account,
				"remarks": remarks
			})
		)
		
		gl_entries.append(
			doc.get_gl_dict({
				"account": hr_settings.commission_expense_account,
				"debit": val.amt,
				"against": emp,
				"remarks": remarks,
				"cost_center": cost_center or val['cost_center']
			})
		)
	
	if len(gl_entries) > 0:
		doc.make_gl_entries(gl_entries=gl_entries)