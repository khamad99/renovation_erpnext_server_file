import frappe
from erpnext.stock.report.stock_ledger.stock_ledger import get_warehouse_condition
from six import string_types
from frappe.utils import flt
import json


@frappe.whitelist()
def get_valuation_rate(item_filters=None, warehouse=None):
    """ Get weighted average of valuation rate from all warehouses """

    conditions = "where name is not null"
    wcon = ''
    if warehouse:
        wcon = get_warehouse_condition(warehouse)
        if wcon:
            wcon = " and " + wcon
            conditions += wcon

    total_qty, total_value, valuation_rate = 0.0, 0.0, 0.0
    items = frappe._dict()
    if item_filters and isinstance(item_filters, string_types):
        item_filters = json.loads(item_filters)
    for item in frappe.get_all("Item", filters=item_filters, fields=['name', 'item_name']):
        items[item.name] = frappe._dict(item.update({
            "total_qty": 0.0,
            "total_value": 0.0,
            "valuation_rate": 0.0
        }))
    items_keys = items.keys()
    if items_keys:
        conditions += " and item_code in ('{}')".format("', '".join(items_keys))
    for d in frappe.db.sql("""select item_code, actual_qty, stock_value from `tabBin`
        {}""".format(conditions), as_dict=1):
        if d.item_code not in items_keys:
            continue
        items[d.item_code]["total_qty"] += flt(d.actual_qty)
        items[d.item_code]["total_value"] += flt(d.stock_value)
    for key, item in items.items():
        valuation_rate = 0.0
        if item.get("total_qty"):
            valuation_rate = item["total_value"] / item["total_qty"]

        if valuation_rate <= 0:
            last_valuation_rate = frappe.db.sql("""select valuation_rate
                from `tabStock Ledger Entry`
                where item_code='{}' {} and valuation_rate > 0
                order by posting_date desc, posting_time desc, name desc limit 1""".format(item.item_code, wcon))

            valuation_rate = flt(last_valuation_rate[0][0]) if last_valuation_rate else 0

        if not valuation_rate:
            valuation_rate = frappe.db.get_value("Item", item.item_code, "valuation_rate")
        item["valuation_rate"] = valuation_rate

    return items

@frappe.whitelist(allow_guest=True)
def get_items_sold_together(item_code, fields=None, invoice=None, customer_group=None, customer=None, linit_start=0, limit_per_page=10):
	frappe.has_permission('Item', throw=True)
	if not frappe.db.exists('Item', item_code):
		return []
	conditions = ''
	if invoice:
		conditions += " and si.name='{}'".format(invoice)
	if customer:
		conditions += " and si.customer='{}'".format(customer)
	if not fields:
		fields = "tabItem.*"
	elif isinstance(fields, (tuple, list)):
		if isinstance(fields, tuple):
			fields = list(fields)
		for i, f in enumerate(fields):
			if '.' not in f:
				fields[i] = 'tabItem.{}'.format(f)
		fields = ", ".join(fields)
	elif isinstance(fields, string_types) and '.' not in fields:
		fields = 'tabItem.{}'.format(fields)
	if not customer_group:
		customer_group = "All Customer Groups"
	cglft, cgrgt = frappe.db.get_value('Customer Group', customer_group, ['lft', 'rgt'])
	if cglft and cgrgt:
		conditions += " and tabCustomer.customer_group in (select name from `tabCustomer Group` where lft >= {0} and rgt <= {1})".format(cglft, cgrgt)

	items = frappe.db.sql("""select {fields}, (select count(item_code) from `tabSales Invoice Item` where item_code=sit.item_code) as total_seles
	 from `tabSales Invoice` si right join `tabSales Invoice Item` sit on si.name = sit.parent
	left join tabItem on sit.item_code=tabItem.name
	right join tabCustomer on si.customer=tabCustomer.name
	where sit.parent in (select parent from `tabSales Invoice Item` where item_code = '{item_code}' ) and sit.item_code !='{item_code}'
	{con} group by sit.item_code order by total_seles desc limit {linit_start}, {limit_per_page}""".format(item_code=item_code, con=conditions,
	 linit_start=linit_start, limit_per_page=limit_per_page, fields=fields), as_dict=True)
	return items
