from renovation_erpnext.renovation_pos.item import clearItemCache
from renovation_erpnext.doc_events.stock_ledger_entry import on_stock_update
import frappe

def on_update(doc, method):
    set_template_item_price_if_not_exists(doc)
    clearItemCache(doc.item_code)
    on_stock_update(doc.item_code, 0, None, None, 1)
    on_stock_update(doc.item_code, 0, None, None, 1, 'Guest')


def set_template_item_price_if_not_exists(doc):
    variant_of = frappe.db.get_value('Item', doc.item_code, 'variant_of')
    if not variant_of or frappe.db.exists(doc.doctype, {'item_code':variant_of, 'price_list': doc.price_list}):
        return
    item = frappe.get_doc('Item', variant_of)
    new_doc = frappe.new_doc(doc.doctype)
    args = doc.as_dict()
    del args['name']
    args.update({
        'item_code': item.name,
        'item_name': item.item_name,
        'description': item.description
    })
    new_doc.update(args)
    new_doc.insert()
    