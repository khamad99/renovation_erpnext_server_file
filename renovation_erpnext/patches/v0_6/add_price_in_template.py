import frappe


def execute():
    frappe.reload_doc('stock','doctype', 'item')
    frappe.reload_doc('stock','doctype', 'item_price')
    non_price_template = frappe.db.sql('''select distinct `tabItem Price`.name from tabItem
    RIGHT JOIN `tabItem Price` ON tabItem.name=`tabItem Price`.item_code
    WHERE coalesce(tabItem.variant_of, "")!="" AND tabItem.variant_of not in (select `tabItem Price`.item_code from `tabItem Price`
     where `tabItem Price`.item_code=tabItem.variant_of) ''')
    names = set([x[0] for x in non_price_template])
    for x in names:
        doc = frappe.get_doc('Item Price', x)
        doc.save()
