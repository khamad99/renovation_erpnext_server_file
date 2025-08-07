import frappe, json
from six import string_types

@frappe.whitelist()
def make_waste_entry(doc):

    if isinstance(doc, string_types):
        doc = json.loads(doc)

    if not doc.get("company"):
        from erpnext import get_default_company
        doc["company"] = get_default_company()
    expense_account = frappe.db.get_value("Company", doc.get("company"), "default_stock_loss_account")
    if not expense_account:
        frappe.throw("Please define expense account in Company")

    doc["doctype"] = "Stock Entry"
    doc = frappe.get_doc(doc)
    # required to add a property setter for the field naming_series ?
    doc.naming_series = "WE-"
    doc.purpose = "Material Issue"
    
    for item in doc.items or []:
        item.expense_account = expense_account
    
    doc.submit()
    return doc.as_dict()