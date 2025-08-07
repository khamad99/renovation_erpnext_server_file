import frappe, json, copy, re
from frappe import _
from six import string_types
from renovation_erpnext import append_custom_fields
from renovation_erpnext.renovation_stocks.item_price import get_item_prices
from renovation_core.utils.images import get_attachments
from frappe.model.db_query import DatabaseQuery
from frappe.utils import today

from erpnext.accounts.doctype.pricing_rule.pricing_rule import get_pricing_rule_for_item
# As mentioned in
# LTS-Renovation-POS/docs/item/intro.md
# Item = {
#    item_name: string;
#    item_code: string;
#    description: string;
#    thumbnail_url: string;
#    prices: {  
#        "Standard Selling": 20,
#        "Price List A": 50
#    }
#    quantity: number;
#    has_variants: boolean;
#    variant_of: item_code (string);
#    variants: Item[]; //.. array of items ...
    
#    ------- Customer specific field is also welcomed
#    [x: string]: data;
# }

@frappe.whitelist(allow_guest=True)
def getItem(item_code, warehouse=None, pricing_rule_args={}, fields=None):
	
	# DO NOT PASS pricing_rule_args when calling getItems()
	# Inefficient
	
	def apply_prule(item, args):
		apply_pricing_rule([item], args)
		
	ret = frappe.cache().hget("renovation_item", item_code)
	if ret:
		apply_prule(ret, pricing_rule_args)
		return filter_fields(ret, fields)

	item = frappe.get_doc("Item", item_code)
	
	
	# all fieldnames should match actual fieldname
	ret = frappe._dict({
		"item_name": item.item_name,
		"item_code": item.item_code,
		"item_group": item.item_group,
		"name": item.name,
		"description": item.description,
		"has_variants": item.has_variants,
		"variant_of": item.variant_of,
		"is_stock_item": item.is_stock_item,
		"stock_uom": item.stock_uom,
		"brand": item.brand,
		"standard_rate": item.standard_rate,
		"_liked_by": item._liked_by or "[]"
	})

	ret["__images"] = get_attachments("Item", item_code, only_images=True, ignore_permissions=True)
	# loop through images and find default
	for f in ret["__images"]:
		if item.image == f.file_url or item.website_image == f.file_url:
			f['primary'] = 1
	
	if item.has_variants:
		# get all variants
		# and put in ret.variants []
		ret.variants = []
		for v in frappe.get_list("Item", {"variant_of": item_code, 'disabled': 0}):
			v = getItem(v.name, warehouse)
			if not v["__images"] or len(v["__images"]) == 0:
				v["__images"] = ret["__images"]
			ret.variants.append(v)
	
	# Templates do not have stock
	else:
		if item.variant_of:
			ret.attributes = [{"attribute": x.attribute, "attribute_value": x.attribute_value} for x in item.attributes]
		
		# UOM
		uoms = {}
		uoms[item.stock_uom] = 1
		for u in item.uoms:
			uoms[u.uom] = u.conversion_factor
		ret["__uoms"] = uoms
		if item.is_stock_item:
			# getting stock from bin
			filters = {
				"item_code": item_code
			}
			# if warehouse:
			# 	filters["warehouse"] = warehouse
			
			ret["__stocks"] = {}
			bin_fields = [
				"actual_qty", "reserved_qty", "ordered_qty", "indented_qty", "planned_qty", "projected_qty",
				"reserved_qty_for_production", "reserved_qty_for_sub_contract",
				"warehouse"
			]
			for b in frappe.get_list("Bin", filters=filters, fields=bin_fields):
				ret["__stocks"][b.warehouse] = b
				ret["__stocks"][b.warehouse]["available_qty"] = b.actual_qty - b.reserved_qty - b.reserved_qty_for_production
		
	# Prices
	ret["__prices"] = get_item_prices(item_code, ignore_permissions=True) or {}
	if item_code in ret["__prices"]:
		ret["__prices"] = ret["__prices"][item_code]
	
	append_custom_fields("Item", item, ret)
	# one more method to append any field will be great
	# Renovation POS Settings -> Data field seperated by commas ?
	
	# rename renovation_pos_options -> pos_options
	options_docs = ret.pop("renovation_pos_options")
	ret.pos_options = []
	for item in options_docs:
		op = getItem(item.item_code)
		op.qty = item.qty
		op.uom = item.uom
		op.rate = item.rate
		op.change_qty_with_parent = item.get("change_qty_with_parent", 0)
		ret.pos_options.append(op)
	
	frappe.cache().hset("renovation_item", item_code, ret)
	
	apply_prule(ret, pricing_rule_args)
	return filter_fields(ret, fields)

def item_on_update(doc, is_stock_update=None):
	if isinstance(doc, string_types):
		doc = getItem(doc)
	if doc.variant_of:
		clearItemCache(doc.variant_of)
	elif doc.has_variants:
		variants = doc.get("variants") or frappe.get_list("Item", {"variant_of": doc.name})
		for f in variants:
			clearItemCache(f.name)
	clearItemCache(doc.name)

	if is_stock_update:
		# stock update events are dealt by Stock Ledger Entry
		return
	socketio_data = frappe._dict({
		"item": doc.name,
		"item_group": doc.item_group,
	})
	event = "item_update"
	
	if doc.variant_of:
		socketio_data.variant_of = doc.variant_of
	
	# how after_commit=True events are handled by frappe
	existing = [e for e in frappe.local.realtime_log if e[0] == event and e[1].item == doc.name]
	if len(existing) == 0:
		frappe.publish_realtime(event, socketio_data, after_commit=True)

def clearItemCache(item_code):
	if not isinstance(item_code, string_types):
		return
	frappe.cache().hdel("renovation_item", item_code)
	variant_of = frappe.db.get_value("Item", item_code, "variant_of")
	if variant_of:
		frappe.cache().hdel("renovation_item", variant_of)

def clearAllItemsFromCache():
	for item in frappe.cache().hgetall("renovation_item").keys():
		frappe.cache().hdel("renovation_item", item)

@frappe.whitelist(allow_guest=True)
def getItemGroups(name=None, parent=None):
	# Assumes nobody renames default parent
	
	fields = ["name", "is_group", "item_group_name", "image"]
	fields.extend([x.fieldname for x in frappe.get_all("Custom Field", filters={"dt": "Item Group"}, fields=["fieldname"])])
	if name:
		# return single item on name
		ret = frappe.get_value("Item Group", {"name": name}, fieldname=fields, as_dict=1)
		if ret and ret.is_group:
			ret.children = getItemGroups(parent=ret.name)
	else:
		# return list for parent
		ret = []
		for i in frappe.get_list("Item Group", filters={"parent_item_group": parent}, fields=fields):
			if i.is_group:
				i.children = getItemGroups(parent=i.name)
			ret.append(i)
	return ret

@frappe.whitelist(allow_guest=True)
def getItems(fields=[], filters={}, or_filters=[], order_by="", limit_start=0, limit_page_length=9999,
		with_stock_balance=False, with_prices_defined=False, pricing_rule_args={}, price_filter=None):
	
	if not filters:
		filters = {}
	
	if isinstance(fields, string_types) and "[" in fields: # wierd frappe form_dict parsing -> app.py#131
		fields = json.loads(fields)
	
	def can_return(item):
		if with_prices_defined and len(item["__prices"]) == 0:
			return False
		elif item.is_stock_item and with_stock_balance:
			if len(item["__stocks"]) == 0:
				return False
			stocks = item["__stocks"]
			if len([w for w in stocks if stocks[w].available_qty > 0]) == 0:
				return False
		return True
	

	items = getItemsMatchingConditions(
		filters=filters, or_filters=or_filters,
		order_by=order_by, limit_start=limit_start,
		limit_page_length=limit_page_length,
		with_stock_balance=with_stock_balance,
		with_prices_defined=with_prices_defined, price_filter=price_filter)

	ret = []
	for i in items:
		it = getItem(i.name, pricing_rule_args=None, fields=None) # mandatory
		if not it.has_variants and not can_return(it):
			continue
		elif it.variants:
			# loop through variants
			it.variants[:] = [x for x in it.variants if can_return(x)]
			if len(it.variants) == 0:
				continue
		ret.append(it)
	
	# O(n)
	if (not fields or len(fields) == 0) or "pricing_rule" in fields:
		apply_pricing_rule(ret, pricing_rule_args)
	
	# Filter Fields
	filtered = ret
	if fields and len(fields) > 0:
		filtered = []
		ret_variants = "variants" in fields
		for i in ret:
			if ret_variants and i.variants:
				i.variants[:] = [filter_fields(x, fields) for x in i.variants]
			filtered.append(filter_fields(i, fields))
		ret = filtered
	
	if len(ret) > 75:
		frappe.msgprint("Warning: Too big response. Consider paginating")
	return ret
	
@frappe.whitelist()
def get_pricing_rules_on_item(item_code):
	"""
	Existing get_pricing_rules defined in erpnext has many other conditions
	This is just on Item
	"""
	item = frappe.get_doc("Item", item_code)
	
	def _get_tree_conditions(args, parenttype, allow_blank=True):
		field = frappe.scrub(parenttype)
		condition = ""
		if args.get(field):
			try:
				lft, rgt = frappe.db.get_value(parenttype, args.get(field), ["lft", "rgt"])
			except TypeError:
				frappe.throw(_("Invalid {0}").format(args.get(field)))

			parent_groups = frappe.db.sql_list("""select name from `tab%s`
				where lft<=%s and rgt>=%s""" % (parenttype, '%s', '%s'), (lft, rgt))

			if parent_groups:
				if allow_blank: parent_groups.append('')
				condition = " ifnull("+field+", '') in (" + \
					", ".join([frappe.db.escape(d) for d in parent_groups])+")"
		return condition
		
	item_variant_condition = ""
	values =  {"item_code": item_code, "brand": item.get("brand")}

	item_group_condition = _get_tree_conditions(item, "Item Group", False)
	if item_group_condition:
		item_group_condition = " or " + item_group_condition
	
	if item.variant_of:
		item_variant_condition = ' or item_code=%(variant_of)s '
		values['variant_of'] = item.variant_of
	
	
	return frappe.db.sql("""select * from `tabPricing Rule`
		where (item_code=%(item_code)s {item_variant_condition} {item_group_condition} or brand=%(brand)s)
			and docstatus < 2 and disable = 0
		order by priority desc, name desc""".format(
			item_group_condition = item_group_condition,
			item_variant_condition = item_variant_condition), values, as_dict=1)

def apply_pricing_rule(items, pricing_rule_args):
	if pricing_rule_args == None:
		return
	
	process_price_rule_args(pricing_rule_args)
	if not pricing_rule_args.get("price_list"):
		pricing_rule_args["price_list"] = "Standard Selling"
	price_list = pricing_rule_args.get("price_list") 
	
	def apply(item):
		i = get_pricing_rule_arg_item(item, pricing_rule_args.get("doctype") or "Sales Invoice")
		args_copy = copy.deepcopy(pricing_rule_args)
		args_copy.update(i)
		args_copy = frappe._dict(args_copy)
		item.pricing_rule = get_pricing_rule_for_item(args_copy)
		if not item.pricing_rule.get("pricing_rules"):
			item.pricing_rule = {}
		if "__prices" in item and item.pricing_rule.get("pricing_rules"): # __ gives attr error in frappe
			item["__prices"]["pricing_rule_applied"] = get_price_ruled_price(item, item.pricing_rule, item["__prices"].get(price_list) or item.get("standard_rate") or 0)
			if frappe.get_meta('Pricing Rule').has_field('item_base_on_ratio'):
				item['__free_items'] = {'free_item': None, 'buy_qty': 0, 'free_qty': 0, 'x_by_x_model':0}
				v = frappe.db.get_value('Pricing Rule', {"name":item.pricing_rule.get("pricing_rules"), "price_or_product_discount": "Product"}, ['qty as buy_qty', 'free_qty', 'same_item', 'free_item', 'free_item_rate', 'item_base_on_ratio as x_by_x_model'],as_dict=True, cache=True)
				if v:
					if v.same_item:
						v.free_item = item.item_code
					item['__free_items'].update(v)
	
	for item in items:
		apply(item)
		if item.variants:
			for v in item.variants:
				apply(v)


@frappe.whitelist(allow_guest = True)
def check_get_pricing_rule_for_item(args):
	return get_pricing_rule_for_item(frappe._dict(args))


def filter_fields(item, fields):
	if not fields or len(fields) == 0:
		return item
	
	return {f: item.get(f) for f in fields if f in item}

def get_price_ruled_price(item, price_rule, base_rate):
	rate = price_rule.price_list_rate or base_rate
	if price_rule.margin_type == "Percentage":
		rate = rate + rate * price_rule.margin_rate_or_amount / 100
	else:
		rate = rate + (price_rule.margin_rate_or_amount or 0)
	
	if price_rule.pricing_rule_for == "Percentage":
		if price_rule.discount_percentage:
			rate = rate * (100 - price_rule.discount_percentage) / 100
	elif price_rule.pricing_rule_for == "Discount Amount":
		rate -= price_rule.discount_amount
	else:
		rate = price_rule.rate
	
	return rate

def process_price_rule_args(args):
	if args == None:
		return
	if not args.get("company"):
		companies = frappe.get_all("Company")
		if len(companies) > 0:
			args["company"] = companies[0].name
	if not args.get("transaction_type"):
		args["transaction_type"] = "selling"
	if not args.get("conversion_rate"):
		args["conversion_rate"] = 1
	if not args.get("transaction_date"):
		args["transaction_date"] = today()

def get_pricing_rule_arg_item(i, doctype):
	return {"name": i.name, "item_code": i.name, "item_group": i.item_group, "brand": i.brand, "doctype": doctype or "Sales Invoice", "variant_of": i.get("variant_of")}


def getItemsMatchingConditions(fields=[], filters={}, or_filters=[], order_by="", limit_start=0, limit_page_length=9999,
		with_stock_balance=False, with_prices_defined=False, pricing_rule_args={}, price_filter=None):
	
	if not filters:
		filters={}
	
	if isinstance(fields, string_types) and "[" in fields: # wierd frappe form_dict parsing -> app.py#131
		fields = json.loads(fields)
	
	
	_joins = []
	_conditions = []
	_order_by = []

	# item variant conditions and join
	v_joins = []
	v_conditions = []

	if with_stock_balance:
		# Dont omit is_stock_item: 0 (Templates, Bundles)
		# LEFT JOIN is reqd for that
		_joins.append("LEFT JOIN `tabBin` bin ON item.name = bin.item_code")
		
		# The following includes Templates, Bundles etc
		_conditions.append("""(
			item.is_stock_item != 1
			OR
			(bin.actual_qty - bin.reserved_qty - bin.reserved_qty_for_production) > 0
		)""")

		# The following will check if variant will have stock
		v_joins.append("LEFT JOIN `tabBin` v_bin ON v_item.name = v_bin.item_code")
		v_conditions.append("""
				(
					v_item.is_stock_item != 1
					OR
					(v_bin.actual_qty - v_bin.reserved_qty - v_bin.reserved_qty_for_production) > 0
				)
		""")

		if isinstance(with_stock_balance, string_types):
			# The following for checking stock in a particular warehouse
			_conditions.append("""(
				item.is_stock_item != 1
				OR
				bin.warehouse = '{}'
			)""".format(with_stock_balance))
	
	if price_filter or with_prices_defined:
		_joins.append("JOIN `tabItem Price` price ON item.name = price.item_code")
		v_joins.append("JOIN `tabItem Price` v_price ON v_item.name = v_price.item_code")
		if price_filter:
			_conditions.append("price.price_list = '{}'".format(price_filter.get("price_list")))
			v_conditions.append("v_price.price_list = '{}'".format(price_filter.get("price_list")))
			min = price_filter.get("min", None)
			max = price_filter.get("max", None)
			price_sort = price_filter.get("order_by", None)
			if min:
				_conditions.append("price.price_list_rate >= {}".format(min))
				v_conditions.append("v_price.price_list_rate >= {}".format(min))
			if max:
				_conditions.append("price.price_list_rate <= {}".format(max))
				v_conditions.append("v_price.price_list_rate <= {}".format(max))
			if price_sort:
				_order_by.append("price.price_list_rate {}".format(price_sort))
		elif isinstance (with_prices_defined, string_types):
			_conditions.append("price.price_list = '{}'".format(with_prices_defined))
			v_conditions.append("v_price.price_list = '{}'".format(with_prices_defined))
	
	_order_by_arr = []
	# We accept item.*, bin.*, price.*
	for column in (order_by or  "").split(","):
		if not column.strip():
			continue
		if "." in column:
			_order_by.append(column)
		else:
			_order_by.append("item." + column)
	order_by = ", ".join(_order_by_arr)

	# Add disable check.
	filters['disabled'] = 0

	q = DatabaseQuery("Item")
	q.fields = ["distinct name"]
	q.filters = filters
	q.or_filters = or_filters
	q.with_childnames = False
	q.order_by = order_by
	q.group_by = None
	q.limit_start=limit_start
	q.limit_page_length=limit_page_length
	q.strict = False
	args = q.prepare_args()
	
	args.limit = q.add_limit()
	args.joins = " ".join(_joins)
	
	if args.conditions:
		args.conditions = "where " + args.conditions.replace("`tabItem`", "item")
	
	if len(v_conditions) or len(v_joins):
		# IN Subquery
		# Perf details: https://stackoverflow.com/questions/13741582/differences-between-equal-sign-and-in-with-subquery
		_conditions.append("""(
			item.has_variants != 1
			OR
			item.name IN (
				SELECT 
					DISTINCT v_item.variant_of
				FROM `tabItem` v_item {joins}
				WHERE v_item.variant_of = item.name
				AND {conditions}
			)
		)""".format(joins=" ".join(v_joins), conditions=" AND ".join(v_conditions)))
	
	_conditions = " AND ".join(_conditions)
	if _conditions:
		args.conditions = args.conditions + " AND " + _conditions if args.conditions else "where " + _conditions
	
	args.order_by = args.order_by.replace("`tabItem`", "item")
	_order_by = ", ".join(_order_by)
	if _order_by:
		# args.order_by will have idx and modified ordering
		# named regex replace: https://stackoverflow.com/a/24514054/2041598
		order_by_reg = re.compile(r'order by (?P<cl>.*)')
		args.order_by = order_by_reg.sub(r'order by '+ _order_by + r', \g<cl>', args.order_by)

	
	query = """SELECT
		DISTINCT item.name
	FROM `tabItem` item
	{joins}
	{conditions}
	{order_by}
	{limit}
	""".format(**args)
	return frappe.db.sql(query, as_dict=1)
